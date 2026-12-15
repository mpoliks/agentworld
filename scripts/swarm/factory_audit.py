"""Read-only replay audit of Factory V1. Never requests decisions or writes into a run.

    .venv/bin/python -m scripts.swarm.factory_audit                 # gemma4 seeds 1-3
    .venv/bin/python -m scripts.swarm.factory_audit --json out.json

For every agent-turn it records the state the agent saw immediately after
`begin` (free vs reserved slots, spendable vs escrowed credits, usable input
variety, feasible operations) and the state at the moment its action was
settled, then classifies the outcome: executed, lost race, or rejected with a
disaggregated reason (energy, storage, both, one-offer rule, ...). V1 combines
energy and storage into one receipt; the audit separates them from state.
"""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from scripts.open_models import ROOT
from scripts.swarm.factory import AGENTS, ARMS, END, GOODS, SPLIT, STORAGE, Factory
from scripts.swarm.factory_study import CUT, segment

RUNS = ROOT / ".agentworld/runs/factory-v1"
WINDOWS = {"warmup": (0, 8), "taper": (8, CUT), "early": (CUT, SPLIT), "late": (SPLIT, END)}
EXCHANGE = ("ask", "bid", "take", "joint", "charter")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def capacity(m):
    return getattr(m, "storage", STORAGE)


def feasible(m, a):
    """Operations whose preconditions hold in this snapshot. Not a promise of winning a race."""
    holdings = m.holdings(a)
    free = capacity(m) - holdings
    goods = sorted({u.good for u in m.stock[a]})
    has_offer = a in m.board
    ops = {"idle": True, "say": True, "cancel": has_offer}
    ops["make"] = [g for g in GOODS if free > 0 and m.energy[a] >= m.cost(a, g)]
    ops["build"] = len(goods) >= 2
    ops["ask"] = [] if has_offer else goods
    ops["bid"] = not has_offer and m.cash[a] >= 1
    ops["joint"] = not has_offer and len(goods) >= 1
    ops["charter"] = not has_offer and goods != [] and a not in m.charters
    pact = m.charters.get(a)
    ops["contribute"] = bool(
        pact and a not in pact.pledged and any(u.good == pact.inputs[a] for u in m.stock[a])
    )
    ops["leave"] = pact is not None
    takes = []
    for key, o in sorted(m.board.items()):
        if o.owner == a:
            continue
        if o.kind == "human":
            ok = any(u.good == o.good for u in m.stock[a])
        elif o.kind == "ask":
            ok = m.cash[a] >= o.price and free > 0
        elif o.kind == "bid":
            ok = any(u.good == o.good for u in m.stock[a])
        else:  # joint / charter
            ok = any(u.good == o.good for u in m.stock[a]) and not (
                o.kind == "charter"
                and (a in m.charters or (a in m.board and m.board[a].kind == "charter"))
            )
        if ok:
            takes.append(key)
    ops["take"] = takes
    return ops


def snapshot(m, a):
    on_board = m.board.get(a)
    pact = m.charters.get(a)
    holdings = m.holdings(a)
    return {
        "energy": m.energy[a],
        "held": len(m.stock[a]),
        "reserved": int(bool(on_board and on_board.unit)) + int(bool(pact and a in pact.pledged)),
        "free": capacity(m) - holdings,
        "full": holdings >= capacity(m),
        "spendable": m.cash[a],
        "escrowed": on_board.price if on_board and on_board.kind == "bid" else 0,
        "variety": len({u.good for u in m.stock[a]}),
        "has_offer": on_board is not None,
        "feasible": feasible(m, a),
    }


class _Actions(dict):
    """V1 settle reads actions[a] once at the start of each agent's iteration."""

    def __init__(self, data, market):
        super().__init__(data)
        self.market = market

    def __getitem__(self, key):
        self.market._actor = key
        return super().__getitem__(key)


class _Receipts(list):
    """Remembers which agent's settlement produced each line (V1 mixes in counterparty notices)."""

    def __init__(self, owner, market, items=()):
        super().__init__(items)
        self.owner, self.market = owner, market

    def append(self, item):
        if self.market._actor == self.owner:
            self.market.own[self.owner] = item
            self.market.own_at[self.owner] = len(self)
        super().append(item)


class AuditFactory(Factory):
    """Captures the state each agent faces at the instant its action settles."""

    def __init__(self, seed):
        self._actor = None
        self.own, self.own_at = {}, {}
        super().__init__(seed)
        self.at_act = {}

    @property
    def receipts(self):
        return self._receipts

    @receipts.setter
    def receipts(self, value):
        self._receipts = {a: _Receipts(a, self, items) for a, items in value.items()}

    def settle(self, actions):
        self._actor, self.own, self.own_at = None, {}, {}
        try:
            super().settle(_Actions(actions, self))
        finally:
            self._actor = None

    def act(self, a, action):
        self.at_act[a] = {
            "energy": self.energy[a],
            "space": self.space(a),
            "cost": self.cost(a, action.get("good")) if action.get("good") in GOODS else None,
        }
        return super().act(a, action)


def classify(action, result, at):
    op = action.get("op")
    if result == "lost race":
        return "lost_race", None
    if result == "need energy or storage":
        low = at["cost"] is not None and at["energy"] < at["cost"]
        full = not at["space"]
        return "rejected", ("energy+storage" if low and full else "energy" if low else "storage")
    if result == "storage full":
        return "rejected", "storage"
    if result == "cancel outstanding offer first":
        return "rejected", "one_offer"
    if op == "cancel" and result != "cancelled":
        return "rejected", "nothing_to_cancel"
    rejected = {
        "invalid offer",
        "unavailable",
        "missing input",
        "insufficient credits",
        "invalid price",
        "invalid shares",
        "invalid action",
        "need two distinct goods and a valid output",
        "already committed",
        "no charter",
        "no outstanding contribution",
    }
    if result in rejected:
        return "rejected", result.replace(" ", "_")
    return "executed", None


def replay_rows(root, seed, arm, decide=None):
    """Yield one row per agent-turn for an arm, verifying manifest ancestry and settlement."""
    manifest = root / "manifest.json"
    previous = digest(manifest.read_bytes())
    m = AuditFactory(seed)
    for t in range(1, END + 1):
        path = root / segment(arm, t) / f"{t:02d}.json"
        if not path.exists():
            return
        raw = path.read_bytes()
        saved = json.loads(raw)
        if saved["previous"] != previous:
            raise ValueError(f"Wrong checkpoint ancestry: {path}")
        before = len(m.events)
        m.begin(arm)
        pre = {a: snapshot(m, a) for a in AGENTS}
        actions = {a: saved["turns"][a][0][0] for a in AGENTS}
        m.at_act = {}
        m.settle(actions)
        if m.events[before:] != saved["events"] or m.receipts != saved["receipts"]:
            raise ValueError(f"Replay diverged at {path}")
        m.memo = {a: saved["turns"][a][1] for a in AGENTS}
        previous = digest(raw)
        for a in AGENTS:
            result = m.own[a]
            at = m.at_act.get(a, {"energy": None, "space": None, "cost": None})
            outcome, reason = classify(actions[a], result, at)
            yield {
                "seed": seed,
                "arm": arm,
                "round": t,
                "agent": a,
                "op": actions[a].get("op"),
                "action": actions[a],
                "result": result,
                "outcome": outcome,
                "reason": reason,
                **{f"pre_{k}": v for k, v in pre[a].items()},
            }


def window_of(t):
    return next(name for name, (lo, hi) in WINDOWS.items() if lo < t <= hi)


def tally(rows):
    """Diagnostics with explicit denominators. Zero opportunity is None, not zero."""
    n = len(rows)
    makes = [r for r in rows if r["op"] == "make"]
    reasons = Counter(r["reason"] for r in rows if r["outcome"] == "rejected")
    make_reasons = Counter(r["reason"] for r in makes if r["outcome"] == "rejected")
    two = [r for r in rows if r["pre_variety"] >= 2]
    feasible_make = [r for r in rows if r["pre_feasible"]["make"]]
    idle = [r for r in rows if r["op"] == "idle"]
    return {
        "agent_turns": n,
        "began_full": sum(r["pre_full"] for r in rows),
        "make_attempts": len(makes),
        "make_executed": sum(r["outcome"] == "executed" for r in makes),
        "make_blocked_storage_only": make_reasons["storage"],
        "make_blocked_energy_only": make_reasons["energy"],
        "make_blocked_both": make_reasons["energy+storage"],
        "exchange_storage_full": sum(
            r["op"] in EXCHANGE and r["reason"] == "storage" for r in rows
        ),
        "one_offer_rule": reasons["one_offer"],
        "rejected": sum(r["outcome"] == "rejected" for r in rows),
        "lost_races": sum(r["outcome"] == "lost_race" for r in rows),
        "rejection_reasons": dict(reasons.most_common()),
        "turns_two_goods": len(two),
        "build_attempts_with_two_goods": sum(r["op"] in ("build", "joint", "charter") for r in two),
        "turns_make_feasible": len(feasible_make),
        "idle_with_make_feasible": sum(bool(r["pre_feasible"]["make"]) for r in idle),
        "idle_turns": len(idle),
        "ops": dict(Counter(r["op"] for r in rows).most_common()),
        "blocked_make_rate": (
            (len(makes) - sum(r["outcome"] == "executed" for r in makes)) / len(makes)
            if makes
            else None
        ),
    }


def audit(root_dir, seeds, arms=tuple(ARMS)):
    rows, missing = [], []
    for seed in seeds:
        root = root_dir / f"s{seed}"
        if not (root / "manifest.json").exists():
            missing.append(seed)
            continue
        for arm in arms:
            rows.extend(replay_rows(root, seed, arm))
    report = {"source": str(root_dir), "seeds": seeds, "missing_seeds": missing, "cells": {}}
    for arm in arms:
        for window in WINDOWS:
            subset = [r for r in rows if r["arm"] == arm and window_of(r["round"]) == window]
            if not subset:
                continue
            report["cells"][f"{arm}/{window}"] = {
                "pooled": tally(subset),
                "per_seed": {
                    s: tally([r for r in subset if r["seed"] == s])
                    for s in seeds
                    if s not in missing
                },
            }
    return report, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=RUNS / "gemma4")
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    parser.add_argument("--json", type=Path, help="Write the report here (outside the run)")
    args = parser.parse_args()
    if args.json and args.run.resolve() in args.json.resolve().parents:
        parser.error("refusing to write inside the audited run")
    report, _ = audit(args.run, args.seeds)
    if report["missing_seeds"]:
        print(f"Unavailable evidence: no manifest for seeds {report['missing_seeds']}")
    for cell, data in report["cells"].items():
        p = data["pooled"]
        print(
            f"{cell:22s} turns={p['agent_turns']:3d} full={p['began_full']:3d} "
            f"makes={p['make_attempts']:3d} (storage-only {p['make_blocked_storage_only']}, "
            f"energy {p['make_blocked_energy_only']}, both {p['make_blocked_both']}) "
            f"xfull={p['exchange_storage_full']:2d} one-offer={p['one_offer_rule']:3d} "
            f"rejected={p['rejected']:3d} races={p['lost_races']:2d} "
            f"two-goods={p['turns_two_goods']:3d} builds-tried={p['build_attempts_with_two_goods']}"
        )
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=1) + "\n")


if __name__ == "__main__":
    main()
