"""Run experiment cards.

All runs of a card (every population x seed) advance in lockstep, one round at
a time. Instant policies decide in-process; model requests from every run are
gathered per backend and sent together, so a local server sees a full batch
of concurrent requests each round instead of one at a time.

Spending: a backend with a non-zero price may only be called when the card's
(or command line's) max_usd is above zero. Before each dispatch, every paid
request is priced at a deliberately high estimate, and a run's requests are
sent only if they fit under the cap; otherwise that run stops with status
"budget_exhausted". Actual spend therefore stays at or below the cap unless
the server bills more tokens than requested.
"""

from __future__ import annotations

import time
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from agentworld_lab.agents.model import ChatPolicy, ChoicePolicy
from agentworld_lab.agents.simple import INSTANT
from agentworld_lab.card import BackendSpec, Card, PolicySpec, Population
from agentworld_lab.market.double_auction import DAConfig, DoubleAuction
from agentworld_lab.market.induced import Equilibrium, MarketSpec, draw_market
from agentworld_lab.measures import double_auction_measures
from agentworld_lab.models.base import Price
from agentworld_lab.rng import derived_int, stream


class BudgetError(RuntimeError):
    pass


def make_backend(name: str, spec: BackendSpec):
    price = Price(*spec.price_per_mtok)
    if spec.kind == "openai_compat":
        from agentworld_lab.models.openai_compat import OpenAICompatBackend
        kw = {"base_url": spec.base_url} if spec.base_url else {}
        return OpenAICompatBackend(name, spec.model or "", api_key_env=spec.api_key_env,
                                   temperature=spec.temperature,
                                   max_concurrency=spec.max_concurrency, price=price, **kw)
    if spec.kind == "jev":
        from agentworld_lab.models.jev import JevBackend
        return JevBackend(name, spec.model or "jev-1.13.0", base_url=spec.base_url,
                          api_key_env=spec.api_key_env or "TYPESAFE_API_KEY",
                          max_concurrency=spec.max_concurrency, price=price)
    if spec.kind == "fake_chat":
        from agentworld_lab.models.fake import FakeChatBackend
        return FakeChatBackend(name, malformed_rate=spec.malformed_rate, price=price)
    if spec.kind == "fake_choice":
        from agentworld_lab.models.fake import FakeChoiceBackend
        return FakeChoiceBackend(name, price=price)
    raise ValueError(spec.kind)


def make_policy(spec: PolicySpec):
    if spec.policy in INSTANT:
        return INSTANT[spec.policy](**spec.params)
    if spec.policy == "chat":
        return ChatPolicy(spec.backend, framing=spec.framing, **spec.params)
    return ChoicePolicy(spec.backend, framing=spec.framing, **spec.params)


@dataclass
class Run:
    run_id: str
    card: Card
    population: Population
    seed: int
    spec: MarketSpec
    eq: Equilibrium
    market: DoubleAuction
    policies: dict
    agent_rng: np.random.Generator
    decisions: list[dict] = field(default_factory=list)
    calls: list[dict] = field(default_factory=list)
    status: str = "running"
    started: float = field(default_factory=time.time)
    finished: float | None = None
    usd: float = 0.0


def build_runs(card: Card, populations: list[str] | None = None,
               seeds: int | None = None) -> list[Run]:
    env = card.environment
    runs = []
    pops = [p for p in card.populations if not populations or p.name in populations]
    if populations and len(pops) != len(set(populations)):
        raise ValueError(f"unknown population in {populations}")
    n = seeds if seeds is not None else card.seeds
    for pop in pops:
        for s in range(card.seed_offset, card.seed_offset + n):
            # The market draw depends only on the seed, so every population
            # faces the same values and costs at a given seed (paired design).
            spec = draw_market(stream(s, "market"), env.n_buyers, env.n_sellers,
                               env.units_per_trader, env.value_range, env.cost_range,
                               env.price_range)
            cfg = DAConfig(env.rounds_per_period, env.periods, env.improvement_rule,
                           env.clear_on_trade)
            market = DoubleAuction(spec, cfg, stream(s, "arrival"))
            policies = {t.id: make_policy(pop.buyers if t.role == "buyer" else pop.sellers)
                        for t in spec.traders}
            runs.append(Run(f"{card.name}.{pop.name}.s{s}", card, pop, s, spec,
                            spec.equilibrium(), market, policies, stream(s, f"agents:{pop.name}")))
    return runs


def execute(runs: list[Run], backends: dict, max_usd: float,
            progress: Callable[[str], None] | None = None) -> list[Run]:
    card = runs[0].card if runs else None
    if card:
        paid = [n for n, s in card.backends.items() if s.paid and n in backends]
        if paid and max_usd <= 0:
            raise BudgetError(f"backends {paid} charge money; set max_usd above zero to use them")
    spent = 0.0
    round_no = 0
    while True:
        active = [r for r in runs if r.status == "running" and not r.market.done]
        if not active:
            break
        pending: dict[str, list] = defaultdict(list)
        actions: dict[str, dict] = {}
        for r in active:
            m = r.market
            acts = {}
            for tid in m.active():
                obs = m.observe(tid)
                pol = r.policies[tid]
                base = {"run_id": r.run_id, "period": m.period, "round": m.round, "agent": tid,
                        "role": obs["role"], "policy": pol.name, "substrate": pol.substrate}
                if getattr(pol, "kind", None) in ("chat", "choice"):
                    key = f"{r.run_id}|{m.period}|{m.round}|{tid}"
                    seed = derived_int(r.seed, f"{r.population.name}|{m.period}|{m.round}|{tid}")
                    req = pol.request(obs, key, seed, m.cfg.improvement_rule)
                    pending[pol.backend].append((r, tid, pol, req, obs, seed, base))
                else:
                    a = pol.act(obs, r.agent_rng)
                    acts[tid] = a
                    r.decisions.append({**base, "kind": a.kind, "price": a.price,
                                        "parse_status": "instant"})
            actions[r.run_id] = acts
        for bname, items in pending.items():
            be = backends[bname]
            if card and card.backends[bname].paid:
                items, _ = _affordable(items, card.backends[bname], spent, max_usd)
                if not items:
                    continue
            resps = be.complete_many([i[3] for i in items])
            for (r, tid, pol, req, obs, seed, base), resp in zip(items, resps):
                if pol.kind == "chat":
                    a, status = pol.parse(resp, obs)
                else:
                    a, status = pol.parse(resp, obs, seed)
                spent += resp.usd
                r.usd += resp.usd
                actions[r.run_id][tid] = a
                r.decisions.append({**base, "kind": a.kind, "price": a.price,
                                    "parse_status": status})
                r.calls.append({
                    "key": req.key, "agent": tid, "period": base["period"], "round": base["round"],
                    "backend": bname, "model": resp.model, "seed": seed,
                    "prompt": getattr(req, "user", None) or req.state,
                    "options": getattr(req, "options", None),
                    "response": resp.text, "reasoning": resp.reasoning,
                    "probabilities": resp.probabilities, "confidence": resp.confidence,
                    "ok": resp.ok, "error": resp.error, "parse_status": status,
                    "input_tokens": resp.input_tokens, "output_tokens": resp.output_tokens,
                    "latency_s": round(resp.latency_s, 3), "usd": resp.usd,
                })
        for r in active:
            if r.status == "running":
                r.market.step(actions[r.run_id])
                if r.market.done:
                    r.status, r.finished = "complete", time.time()
        round_no += 1
        if progress and round_no % 10 == 0:
            progress(f"round {round_no}: {len(active)} runs active, spent ${spent:.4f}")
    for r in runs:
        r.finished = r.finished or time.time()
    return runs


def worst_case_usd(req, spec: BackendSpec) -> float:
    """An upper estimate of one request's price, used before sending it.

    Input is estimated at one token per 3 characters (real tokenisers average
    nearer 4); output at the request's max_tokens for chat models, or a few
    tokens for a typed-decision model, which returns a choice.
    """
    if hasattr(req, "user"):
        chars, out = len(req.system) + len(req.user), req.max_tokens
    else:
        import json
        chars, out = len(json.dumps(req.state)) + len(json.dumps(req.options)) + 200, 16
    return Price(*spec.price_per_mtok).usd(chars // 3 + 1, out)


def _affordable(items: list, spec: BackendSpec, spent: float, cap: float) -> tuple[list, float]:
    """Keep whole runs' requests while their worst-case cost fits under the cap.

    A run whose requests do not fit is stopped (budget_exhausted) rather than
    sent a partial round.
    """
    by_run: dict[int, list] = defaultdict(list)
    for it in items:
        by_run[id(it[0])].append(it)
    keep, committed = [], spent
    for group in by_run.values():
        cost = sum(worst_case_usd(it[3], spec) for it in group)
        if committed + cost <= cap:
            keep.extend(group)
            committed += cost
        else:
            group[0][0].status = "budget_exhausted"
    return keep, committed


def measures(r: Run) -> dict:
    m = double_auction_measures(r.market, r.eq)
    calls = r.calls
    m["model_calls"] = len(calls)
    m["parse_errors"] = sum(1 for c in calls if c["parse_status"].startswith("parse_error"))
    m["model_errors"] = sum(1 for c in calls if c["parse_status"].startswith("model_error"))
    m["input_tokens"] = sum(c["input_tokens"] for c in calls)
    m["output_tokens"] = sum(c["output_tokens"] for c in calls)
    m["usd"] = r.usd
    m["mean_latency_s"] = (sum(c["latency_s"] for c in calls) / len(calls)) if calls else None
    return m


def out_dir_for(base: Path, card: Card) -> Path:
    return base / f"{time.strftime('%Y%m%d-%H%M%S')}-{card.name}"
