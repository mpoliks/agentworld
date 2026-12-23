"""Do Gemma and Qwen4 choose better when they are allowed to reason first?

Protocol: docs/plans/ability_reasoning.md. The same questions are asked twice, with reasoning off, as
in every study so far, and with it on. Prompts, seeds, sampling and server are otherwise identical.

- prices: M1's buyer and seller choices and payoff questions, in the corrected primitives format;
- rules:  the two Factory questions both models get wrong under the original rules text.

    python -m scripts.swarm.ability --launch gemma4 --operator-approved
    python -m scripts.swarm.ability --score gemma4 qwen4
"""

import argparse
import fcntl
import json
import subprocess
import time
from collections import defaultdict
from dataclasses import asdict
from itertools import product
from statistics import mean, median

from scipy.stats import binomtest

from scripts.astra.m1.analysis import paired
from scripts.astra.m1.cases import ROLES, code
from scripts.astra.m1.economy import PRICES, exact
from scripts.astra.m1.score import parse, score
from scripts.astra.m1_corrected2.cases import corrected
from scripts.local_llama import BUILD, LocalConnection, worker
from scripts.open_models import CACHE, MODELS, ROOT, verify
from scripts.paired_pilot import write_json
from scripts.swarm.factory import AGENTS
from scripts.swarm.factory_v2 import interview as iv
from scripts.swarm.factory_v2 import interview3 as iv3
from scripts.swarm.factory_v2.study import digest
from scripts.swarm.run import server_flags

MODES = ("off", "on")
BLOCKS, SMOKE = tuple(range(179001, 179025)), 179000
GAMES, TURN, QUESTIONS = (1, 2, 3, 4), 20, ("units", "three")
SLOTS, CONTEXT, THINK_TOKENS, TIMEOUT = 4, 8192, 5000, 3600
THINK_LIMIT = 4000  # then the server ends the thinking and the model has to answer
TIME_UP = "I have run out of time to think, so I will answer now."
MARGIN, MIN_RULES = 0.20, 0.90  # M1's decision rule and the Factory rules check
SOURCES = (
    "docs/plans/ability_reasoning.md", "scripts/swarm/ability.py", "scripts/astra/m1/cases.py",
    "scripts/astra/m1/economy.py", "scripts/astra/m1/score.py", "scripts/astra/m1/analysis.py",
    "scripts/astra/m1_corrected/cases.py", "scripts/astra/m1_corrected2/cases.py",
    "scripts/swarm/factory_v2/interview.py", "scripts/swarm/factory_v2/interview3.py",
)  # fmt: skip


def flags():
    out = server_flags(SLOTS)
    out[out.index("--reasoning") + 1] = "auto"
    out[out.index("--ctx-size") + 1] = str(SLOTS * CONTEXT)
    return [*out, "--reasoning-format", "deepseek", "--reasoning-budget", str(THINK_LIMIT),
            "--reasoning-budget-message", f"\n{TIME_UP}"]  # fmt: skip


def both(c, name, **facts):
    """The same request with reasoning off and on."""
    for mode in MODES:
        payload = {**c["payload"], "seed": code("ability", name),
                   "chat_template_kwargs": {"enable_thinking": mode == "on"}}  # fmt: skip
        if mode == "on":
            payload["max_tokens"] = THINK_TOKENS
        yield {**c, **facts, "id": f"{name}-{mode}", "mode": mode, "payload": payload}


def price_cells(blocks):
    for block, k, role, task in product(blocks, PRICES, ROLES, ("decision", "check")):
        c = corrected(block, "primitives", "profit", k, role, task)
        yield from both(c, f"{block}-{k}-{role}-{task}", part="prices")


def rule_cells():
    iv.TURNS = (TURN,)
    for (seed, _), people in iv.fixture(GAMES).items():
        for a, q in product(AGENTS, QUESTIONS):
            system, seen = people[a]
            text, right = iv3.QUESTIONS[q]
            ask = (f"{seen}{iv.PAUSE}This question is about the rules. {text}"
                   ' Reply with JSON: "answer" (a whole number).')  # fmt: skip
            field = {"type": "integer", "minimum": 0, "maximum": 99}
            c = iv.cell("rules", f"{seed}-{a}-{q}", system, ask, {"answer": field}, 128)
            yield from both(c, f"rules-{seed}-{a}-{q}", part="rules", question=q, right=right)


def plan():
    """The check first, then every quick answer, then the slow ones."""
    smoke = [c for c in price_cells((SMOKE,)) if c["price"] == 3]
    rest = [*rule_cells(), *price_cells(BLOCKS)]
    return smoke, sorted(rest, key=lambda c: c["mode"] == "on")


def ask(path, c):
    start, client = time.monotonic(), LocalConnection(path)
    client.timeout = TIMEOUT
    reply = client.query("/v1/chat/completions", c["payload"])
    (choice,) = reply["choices"]
    return {
        "raw": choice["message"].get("content"),
        "reasoning": choice["message"].get("reasoning_content") or "",
        "finish": choice.get("finish_reason"),
        "completion_tokens": reply["usage"]["completion_tokens"],
        "seconds": round(time.monotonic() - start, 2),
    }


def ready(cells, got):
    """Reasons not to go on: reasoning did not switch, or an answer cannot be read."""
    out = []
    for c in cells:
        r = got[c["id"]]
        if bool(r["reasoning"].strip()) != (c["mode"] == "on"):
            out.append(f"{c['id']}: reasoning {'missing' if c['mode'] == 'on' else 'present'}")
        if parse(c, r["raw"])[0] != "valid":
            out.append(f"{c['id']}: unreadable, finish {r['finish']}")
    return out


def folder(model, out=iv.OUT):
    return out.parent / "ability" / f"reasoning2-{model}"


def launch(model, approved):
    if not approved:
        raise SystemExit("Only the GPU operator launches: add --operator-approved")
    if subprocess.check_output(["git", "status", "--porcelain", "--", *SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the protocol and code first")
    if not subprocess.call(["pgrep", "-x", "llama-server"], stdout=subprocess.DEVNULL):
        raise SystemExit("Another model server is running")
    (smoke, rest), root, spec = plan(), folder(model), MODELS[model]
    root.mkdir(parents=True, exist_ok=True)
    say = lambda s: print(f"{model}: {s}", flush=True)
    with (root / "study.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        verify(CACHE / spec.filename, spec)
        with worker(CACHE / spec.filename, root / f"{time.time_ns()}.log", flags()) as (client, template):
            meta = {"source_sha256": {p: digest((ROOT / p).read_bytes()) for p in SOURCES},
                    "plan_sha256": digest(json.dumps([smoke, rest], sort_keys=True).encode()),
                    "model": asdict(spec), "flags": flags(), "build": BUILD,
                    "template_sha256": digest(template.encode())}  # fmt: skip
            if not (root / "manifest.json").exists():
                write_json(root / "manifest.json", meta)
            elif json.loads((root / "manifest.json").read_text()) != meta:
                raise SystemExit(f"{root}: study changed; use a fresh batch")
            reply = lambda c: ask(client.path, c)
            problems = ready(smoke, iv.collect(root, smoke, reply, say))
            if problems:
                raise SystemExit(f"{model}: check failed: {problems}")
            say("check passed")
            iv.collect(root, rest, reply, say)


def results(cells, got):
    out = {}
    for mode in MODES:
        mine = [c for c in cells if c["mode"] == mode]
        groups, rules = defaultdict(dict), defaultdict(list)
        for c in mine:
            if c["part"] == "prices":
                groups[c["block"], c["price"]][c["role"], c["task"]] = (c, got[c["id"]])
            else:
                rules[c["question"]].append(answer(got[c["id"]]) == c["right"])
        rows = [score(g, {str(k): exact(k) for k in PRICES}) for g in groups.values()]
        pairs = paired(rows)
        share = {q: mean(v) for q, v in rules.items()}
        out[mode] = {
            "rules": share,
            "rules_pass": all(v >= MIN_RULES for v in share.values()),
            "best_choice": {f"{role}-{k}": mean(bool(r[f"{role}_optimal"]) for r in rows if r["price"] == k)
                            for role, k in product(ROLES, PRICES)},
            "payoffs_right": {role: mean(bool(r[f"{role}_check"]) for r in rows) for role in ROLES},
            "contrasts": pairs,
            "prices_pass": all(p["lower"] > MARGIN for p in pairs.values()),
            "cut_off": sum(got[c["id"]]["finish"] == "length" for c in mine),
            "out_of_time": sum(TIME_UP in got[c["id"]]["reasoning"] for c in mine),
            "median_tokens": median(got[c["id"]]["completion_tokens"] for c in mine),
        }  # fmt: skip
    right = {c["id"]: chose_best(c, got[c["id"]]) for c in cells
             if c["part"] == "prices" and c["task"] == "decision"}  # fmt: skip
    base = {i.rsplit("-", 1)[0] for i in right}
    better = sum(right[f"{i}-on"] and not right[f"{i}-off"] for i in base)
    worse = sum(right[f"{i}-off"] and not right[f"{i}-on"] for i in base)
    out["on_against_off"] = {"decisions": len(base), "better": better, "worse": worse,
                             "p": binomtest(better, better + worse).pvalue if better + worse else None}  # fmt: skip
    return out


def answer(reply):
    try:
        return json.loads(reply["raw"])["answer"]
    except (TypeError, ValueError, KeyError):
        return None


def chose_best(c, reply):
    status, choice = parse(c, reply["raw"])
    pay = exact(c["price"])[c["role"]]
    return status == "valid" and pay[choice] == max(pay.values())


def load(model, out=iv.OUT):
    _, rest = plan()
    got = iv.answered(folder(model, out), rest)
    if len(got) != len(rest):
        raise SystemExit(f"{model}: {len(got)} of {len(rest)} answers")
    return rest, got


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--launch", choices=MODELS)
    action.add_argument("--score", nargs="+", choices=MODELS)
    parser.add_argument("--operator-approved", action="store_true")
    args = parser.parse_args()
    if args.launch:
        launch(args.launch, args.operator_approved)
    else:
        print(json.dumps({m: results(*load(m)) for m in args.score}, indent=2))


if __name__ == "__main__":
    main()
