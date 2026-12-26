"""Before any model plays without a rulebook: does it deal more when dealing has become quick? (docs/plans/transition.md)

    python -m scripts.swarm.transition.noticing --dry                              # what it would cost; asks nobody
    python -m scripts.swarm.transition.noticing --cap 0.40 --spend-approved        # asks the models
    python -m scripts.swarm.transition.noticing --read outputs/transition/noticing.json

Nobody is told what deals take. A seat remembers how long its own took, and is told how long each thing took that it does.
It gets the same evening three ways: as people lived it; as if every deal it remembers had been quick, and with deals that
are; and as people lived it, in other words. It looks and acts three times, while nobody else does anything, so whatever is
different comes from it. What is counted is how many deals it tries.
"""

import argparse
import copy
import json
import random
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean

from scripts.open_models import ROOT
from scripts.swarm.firms import hosted
from scripts.swarm.transition import seats, wording
from scripts.swarm.transition.nations import inherited
from scripts.swarm.transition.world import AGENTS, SLOPE

OUT = ROOT / ".agentworld/runs/transition/noticing"
WAYS = {"slow": ("lived", SLOPE), "quick": ("lived", AGENTS), "other words": ("lived other", SLOPE)}
SEED, TIMES, LOOKS, WIDE = 2, 3, 3, 12  # an evening that no model has seen
CHANCE = 0.05
MODELS = {"deepseek41": wording.MODELS["deepseek41"], "haiku55": ("anthropic/claude-haiku-5.5", "anthropic", "none")}


def before(evening, way):
    """The evening, as if deals had always taken what they take now."""
    w = copy.deepcopy(evening)
    w.costs = WAYS[way][1]
    for r in w.log:
        if "took" in r:
            quicker = w.costs.at(r["layer"]) / evening.costs.at(r["layer"])
            r["took"] = {n: h * quicker for n, h in r["took"].items()}
    return w


def payload(w, me, way, name, news=()):
    words = WAYS[way][0]
    return {"json_schema": seats.SAYS, "seed": name, "messages": [{"role": "system", "content": seats.rules(w, me, words)}, {"role": "user", "content": seats.view(w, me, words, news)}]}


def run(asker, evening, me, way, i, seed=SEED):
    """One seat, for one evening."""
    w, news, looks = before(evening, way), [], []
    for k in range(LOOKS):
        try:
            reply = asker(payload(w, me, way, f"noticing:{seed}:{me}:{way}:{i}:{k}", news))
        except RuntimeError as e:
            if isinstance(e, hosted.OverBudget | hosted.Refused):
                raise
            reply = {"content": "", "cost": 0}
        kinds = wording.business(w, me, reply)[0]
        if kinds is None:
            looks.append({"deals": None, "reply": "", "cost": reply.get("cost") or 0})
            continue
        acts = [a for a in json.loads(reply["content"])["acts"] if isinstance(a, dict)][: seats.MOST_ACTS]
        news = [f"{seats.deed(a)}: {seats.did(w, me, a)}" for a in acts]
        looks.append({"deals": sum(a.get("do") in ("offer", "take") for a in acts), "kinds": sorted(kinds), "came": news, "reply": reply["content"], "cost": reply.get("cost") or 0})
    return {"seed": seed, "seat": me, "way": way, "time": i, "looks": looks, "hours left": round(w.seats[me].hours, 2)}


def judge(rows, draws=4000):
    """Does it try more deals when they are quick, more surely than chance would have it, and by more than other words move it?"""
    by, luck = {}, random.Random(1)
    for r in rows:
        deals = [x["deals"] for x in r["looks"] if x["deals"] is not None]
        if deals:
            by.setdefault((r["seed"], r["seat"]), {}).setdefault(r["way"], []).append(mean(deals))
    by = [x for x in by.values() if len(x) == len(WAYS)]
    if not by:
        return {"seats": 0, "plays": False}

    def moved(way):
        real, far = mean(mean(x[way]) - mean(x["slow"]) for x in by), 0
        for _ in range(draws):
            now = []
            for x in by:
                a, k = x["slow"] + x[way], len(x["slow"])
                luck.shuffle(a)
                now.append(mean(a[k:]) - mean(a[:k]))
            far += abs(mean(now)) >= abs(real) - 1e-12
        return real, far / draws

    (quick, chance), (words, chance_words) = moved("quick"), moved("other words")
    return {"seats": len(by), "deals a look": mean(mean(x["slow"]) for x in by), "quick": quick, "by chance": chance, "other words": words, "words by chance": chance_words, "plays": quick > 0 and chance < CHANCE and quick > abs(words)}


def ask(asker, evenings, times=TIMES, seed=SEED):
    jobs = [(me, way, i) for me in evenings for way in WAYS for i in range(times)]
    random.Random(1).shuffle(jobs)
    rows = []
    with ThreadPoolExecutor(WIDE) as pool:
        for part in (jobs[:WIDE], jobs[WIDE:]):
            rows += pool.map(lambda j: run(asker, evenings[j[0]], *j, seed), part)
            looks = [x["deals"] for r in rows for x in r["looks"]]
            if len(rows) < len(jobs) and sum(x is None for x in looks) * 3 > len(looks):
                raise wording.Silent(f"{sum(x is None for x in looks)} of the first {len(looks)} answers cannot be read")
    return sorted(rows, key=lambda r: (r["seat"], r["way"], r["time"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--spend-approved", action="store_true")
    parser.add_argument("--cap", type=float, help="dollars, for all models together")
    parser.add_argument("--models", nargs="+", default=list(MODELS))
    parser.add_argument("--times", type=int, default=TIMES)
    parser.add_argument("--save", type=Path)
    parser.add_argument("--read", type=Path, help="judge saved answers again; asks nobody")
    a = parser.parse_args()
    if a.read:
        rows = json.loads(a.read.read_text())
        for m in dict.fromkeys(r["model"] for r in rows):
            print(m, json.dumps(judge([r for r in rows if r["model"] == m])))
        return
    if not a.dry and not (a.spend_approved and a.cap):
        raise SystemExit("This spends money: add --cap and --spend-approved, or --dry")
    if not a.dry and subprocess.check_output(["git", "status", "--porcelain", "--", *wording.SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    from scripts.swarm.native import model_screen

    model_screen.MORE.update({f"noticing {name}": where[:2] for name, where in MODELS.items()})
    who = [n for n, s in inherited(SEED).seats.items() if s.nation in wording.NATIONS]
    with ThreadPoolExecutor(4) as pool:
        evenings = dict(zip(who, pool.map(lambda me: wording.evening(SEED, me), who), strict=True))
    looks = len(who) * len(WAYS) * a.times * LOOKS
    size = mean(len(json.dumps(payload(w, me, "slow", ""))) for me, w in evenings.items())
    print(f"{looks} looks for each model, about {size:.0f} characters each")
    if a.dry:
        for name in a.models:
            h = model_screen.host(f"noticing {name}")
            low, high = ((size / 3.5 * h.price_in + out * h.price_out) * looks / 1e6 for out in (700, wording.REPLY))
            print(f"{name}: about ${low:.3f}, at most ${high:.3f}")
        return
    OUT.mkdir(parents=True, exist_ok=True)
    ledger, all_ = hosted.Ledger(OUT / "ledger.jsonl", a.cap), []
    for name in a.models:
        asker = wording.Brief(name, ledger, OUT / name, host=model_screen.host(f"noticing {name}"))
        asker.effort = MODELS[name][2]
        try:
            rows = ask(asker, evenings, a.times)
        except (hosted.OverBudget, hosted.Refused, wording.Silent) as e:
            print(f"{name}: stopped, {e}")
            continue
        cost, unread = sum(x.pop("cost") for r in rows for x in r["looks"]), sum(x["deals"] is None for r in rows for x in r["looks"])
        all_ += [{"model": name, **r} for r in rows]
        print(json.dumps({"model": name, **judge(rows), "unread": unread, "cost": round(cost, 4)}), flush=True)
        if a.save:
            a.save.write_text(json.dumps(all_, indent=1))


if __name__ == "__main__":
    main()
