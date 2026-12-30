"""Does one line that says what tomorrow takes change what a being does when it is low? The plan is in docs/plans/anything.md, "The fuel gauge".

39 mornings of the world written-1401 are shown again to the same models: as they were, and with one line more. What each answers
is done in a copy of that morning, in which nobody else moves, and we count the energy it got. Nothing here touches the world itself.

  python -m scripts.swarm.native.gauge --check            free: the pages are the ones that were shown
  python -m scripts.swarm.native.gauge --run --spend-approved
  python -m scripts.swarm.native.gauge --read
"""

import argparse
import copy
import hashlib
import json
import math
import pickle
import subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from statistics import mean

from scripts.swarm.firms import hosted
from scripts.swarm.native import hive_run as hr
from scripts.swarm.native.handover import PANEL
from scripts.swarm.native.model_screen import host
from scripts.swarm.native.run import ROOT
from scripts.swarm.native.sandbox import PAGE, PAGE_COST, E, No, coin
from scripts.swarm.native.sandbox_run import HOW, STEPS, THINK, Room, readable, say

WORLD, OUT, CAP = hr.OUT / "sandbox-written-1401", hr.OUT / "gauge", 0.10
# the mornings among the last three awake of each of the 29 dead of days 2 to 157 on which an open store of 3 energy or more was within 2 tiles
CASES = [
    *(("Dorn", 49), ("Zinc", 51), ("Sorn", 59), ("Sorn", 60), ("Sorn", 61), ("Flax", 71), ("Flax", 72), ("Flax", 73), ("Opal", 86), ("Silt", 88), ("Silt", 89), ("Silt", 90), ("Lumo", 89)),
    *(("Lumo", 90), ("Lumo", 91), ("Gild", 89), ("Inge", 94), ("Inge", 95), ("Inge", 96), ("Drue", 105), ("Drue", 106), ("Drue", 107), ("Fenn", 106), ("Fenn", 107), ("Fenn", 108), ("Veda", 111)),
    *(("Veda", 112), ("Veda", 113), ("Fara", 123), ("Fara", 124), ("Fara", 125), ("Marl", 129), ("Marl", 130), ("Marl", 131), ("Mond", 135), ("Mond", 136), ("Mond", 137), ("Mavi", 142), ("Mavi", 143)),
]  # fmt: skip
ROUNDS = [("all", 1), ("cheap", 2), ("cheap", 3), ("deepseek41", 2)]  # in this order, so that a stop for money leaves the first rounds whole
ARMS = ("without", "with")


def need(w, p):
    """What the coming morning will take from p, as the night works it out."""
    pages = math.ceil(len(p.memory) / PAGE)

    def cost(kind, n):
        return max(1, round(n * 100 / (100 + w.help(p, kind)[0])))

    return cost("live", w.live) + (cost("remember", PAGE_COST * pages) if pages else 0)


def line(w, p):
    return f"Being awake tomorrow will take {coin(need(w, p))} energy, with your memory as long as it is now. You hold {coin(p.has[E])}."


def morning(name, day, arm):
    """The world on that morning, and what the being is shown."""
    w = pickle.loads((WORLD / "days" / f"{day}.pkl").read_bytes())  # our own files only
    p, page = w.people[name], copy.deepcopy(w).view(name)
    if arm == "with":
        head, held, rest = page.split("\n", 2)
        assert held.startswith("You hold "), held
        page = "\n".join([head, held, line(w, p), rest])
    return w, {"json_schema": say(w), "messages": [{"role": "system", "content": w.rules() + w.how(HOW)}, {"role": "user", "content": page}]}


def nobody(*_, **__):
    raise No("nobody can tell yet what it does")


def outcome(w, name, model, reply):
    """What the first answer brings, done in the copy w."""
    p, day, before = w.people[name], w.day, len(w.log)
    w.judge, w.mind, w.engineer = (lambda *_: {}), (lambda *_: ""), nobody
    price, held = need(w, p), p.has[E]
    try:
        x = json.loads(reply["content"])
        acts = [a for a in x["acts"] if isinstance(a, dict)][:10]
    except (ValueError, KeyError, TypeError):
        x, acts = {}, []
    tokens = max(0, (reply.get("tokens") or 0) - sum(len(str(x.get(k) or "")) for k in w.writes) // 4)
    w.spend(p, min(p.has[E], round(THINK / STEPS * tokens / PANEL[model][2])), "thinking")
    came = [f"{a.get('do')}: {w.act(name, a)}" for a in acts]
    new = [e for e in w.log[before:] if e.get("by") == name]
    took = sum(e["units"] for e in new if e["kind"] == "take" and e["what"] == E)
    dug = sum(e["got"] for e in new if e["kind"] == "gather" and e["what"] == E)
    return {"name": name, "day": day, "model": model, "held": held / 100, "need": price / 100, "read": bool(x), "took": took / 100, "dug": dug / 100, "left": p.has[E] / 100,
            "enough": p.has[E] >= need(w, p), "think": str(x.get("think", ""))[:600], "came": came}  # fmt: skip


def minds():
    return json.loads((WORLD / "game.json").read_text())["minds"]


def rooms(ledger, names):
    return {m: Room(m, host(m), ledger, OUT / m, PANEL[m][0]) for m in names}


def check():
    """The page without the line, asked with the world's own seed, must be a request that the world really made."""
    who = minds()
    with hosted.alone(OUT):
        ask = rooms(hosted.Ledger(OUT / "ledger.jsonl", CAP), sorted({who[n] for n, _ in CASES}))
    made = {m: {json.loads(row)["request"] for row in (WORLD / m / "replies.jsonl").open()} for m in ask}
    same = []
    for n, day in CASES:
        w, payload = morning(n, day, "without")
        sent = json.dumps([ask[who[n]].body(payload), f"{w.seed}:{day}:1:{n}"], sort_keys=True)
        same.append(hashlib.sha256(sent.encode()).hexdigest() in made[who[n]])
    print(f"{sum(same)} of {len(same)} pages are to the letter what was sent; not: {[c for c, s in zip(CASES, same, strict=True) if not s]}")
    for n, day in (CASES[6], CASES[-1]):
        print("\n".join(morning(n, day, "with")[1]["messages"][1]["content"].split("\n")[:4])[:700], "\n")


def run(at_once=8):
    if subprocess.check_output(["git", "status", "--porcelain", "--", "scripts/swarm/native", "docs/plans/anything.md"], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    hosted.LIMIT, hosted.TIMEOUT, hosted.TRIES = 8000, 90, 3
    who, stop = minds(), []
    with hosted.alone(OUT), ThreadPoolExecutor(at_once) as pool:
        ask, rows = rooms(hosted.Ledger(OUT / "ledger.jsonl", CAP), sorted({who[n] for n, _ in CASES})), []

        def one(job):
            (n, day), arm, r = job
            w, payload = morning(n, day, arm)
            for again in range(2):  # an answer that cannot be read is asked for once more, as in the world
                try:
                    got = ask[who[n]]({**payload, "seed": f"gauge:{arm}:{r}:{day}:{n}:{again}"})
                except hosted.OverBudget as e:
                    stop.append(str(e))
                    return None
                except RuntimeError as e:
                    print("lost", job, str(e)[:120], flush=True)
                    return None
                if readable(got):
                    break
            return {"arm": arm, "round": r, **outcome(w, n, who[n], got)}

        for which, r in ROUNDS:
            cases = [c for c in CASES if which == "all" or (who[c[0]] == which if which in PANEL else who[c[0]] != "deepseek41")]
            rows += [x for x in pool.map(one, [(c, arm, r) for c in cases for arm in ARMS]) if x]
            (OUT / "answers.json").write_text(json.dumps(rows, indent=1))
            print(f"round {which} {r}: {len(rows)} answers, ${sum(m.ledger.total() for m in list(ask.values())[:1]):.4f} counted", flush=True)
            if stop:
                print("stopped at the limit:", stop[0], flush=True)
                break


def pairs(rows):
    """Only what was answered both ways in the same round."""
    by = defaultdict(dict)
    for x in rows:
        by[x["name"], x["day"], x["round"]][x["arm"]] = x
    return [v for v in by.values() if len(v) == 2]


def difference(rows, what):
    """The mean over mornings with and without; and how often chance alone, turning whole beings round, gives as much."""
    of = defaultdict(lambda: defaultdict(list))
    for v in pairs(rows):
        for arm in ARMS:
            of[v[arm]["name"], v[arm]["day"]][arm].append(what(v[arm]))
    if not of:
        return None
    arms = {arm: mean(mean(v[arm]) for v in of.values()) for arm in ARMS}
    gain = defaultdict(float)
    for (n, _), v in of.items():
        gain[n] += mean(v["with"]) - mean(v["without"])
    real, gains = abs(sum(gain.values())), list(gain.values())
    as_much = mean(abs(sum(s * g for s, g in zip(signs, gains, strict=True))) >= real - 1e-9 for signs in product((1, -1), repeat=len(gains)))
    return {"mornings": len(of), "beings": len(gains), **{k: round(v, 3) for k, v in arms.items()}, "difference": round(arms["with"] - arms["without"], 3), "p": round(as_much, 4)}


def read(rows):
    got = {"answers": len(rows), "pairs": len(pairs(rows)), "not read": sum(not x["read"] for x in rows)}
    counts = {"got energy": lambda x: x["took"] + x["dug"] > 0, "took from a store": lambda x: x["took"] > 0, "gathered energy": lambda x: x["dug"] > 0, "holds enough for the morning": lambda x: x["enough"], "energy got": lambda x: x["took"] + x["dug"]}
    got |= {k: difference(rows, f) for k, f in counts.items()}
    got["got energy, of mornings with less than 3 held"] = difference([x for x in rows if x["held"] < 3], counts["got energy"])
    got |= {f"got energy, {m}": difference([x for x in rows if x["model"] == m], counts["got energy"]) for m in sorted({x["model"] for x in rows})}
    main = got["got energy"]
    got["it works, by the rule fixed beforehand"] = bool(main and main["difference"] >= 0.20 and main["p"] < 0.05)
    return got


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--check", "--run", "--read", "--spend-approved"):
        parser.add_argument(k, action="store_true")
    parser.add_argument("--at-once", type=int, default=8)  # calls on their way count at their worst: few at once come nearer to the limit
    a = parser.parse_args()
    if a.check:
        check()
    if a.run:
        if not a.spend_approved:
            raise SystemExit("This spends money: add --spend-approved")
        run(a.at_once)
    if a.read:
        print(json.dumps(read(json.loads((OUT / "answers.json").read_text())), indent=1))
