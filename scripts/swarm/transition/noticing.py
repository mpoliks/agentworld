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
SHORT = ("slow", "quick")  # for stronger models, which are dearer: twice each, on another evening, in the world as they would play it
MODELS = {"deepseek41": wording.MODELS["deepseek41"], "haiku55": ("anthropic/claude-haiku-5.5", "anthropic", "none")}


def before(evening, way, agents=False):
    """The evening, as if deals had always taken what they take now. agents: they take over that day, and the ground is open."""
    w = copy.deepcopy(evening)
    if agents:
        w.take_over()
        w.open_ground()
    w.costs = WAYS[way][1]
    for r in w.log:
        if "took" in r:
            quicker = w.costs.at(r["layer"]) / evening.costs.at(r["layer"])
            r["took"] = {n: h * quicker for n, h in r["took"].items()}
    return w


def payload(w, me, way, name, news=()):
    words = WAYS[way][0]
    return {"json_schema": seats.SAYS, "seed": name, "messages": [{"role": "system", "content": seats.rules(w, me, words)}, {"role": "user", "content": seats.view(w, me, words, news)}]}


def run(asker, evening, me, way, i, seed=SEED, agents=False):
    """One seat, for one evening."""
    w, news, looks = before(evening, way, agents), [], []
    for k in range(LOOKS):
        try:
            reply = asker(payload(w, me, way, f"noticing:{seed}:{me}:{way}:{i}:{k}", news))
        except RuntimeError as e:
            if isinstance(e, hosted.OverBudget | hosted.Refused):
                raise
            reply = {"content": "", "cost": 0}
        if agents and "tokens" in reply:
            w.turn(me, reply["prompt_tokens"], reply["tokens"])
        kinds = wording.business(w, me, reply)[0]
        if kinds is None:
            looks.append({"deals": None, "reply": "", "cost": reply.get("cost") or 0})
            continue
        acts = [a for a in json.loads(reply["content"])["acts"] if isinstance(a, dict)][: seats.MOST_ACTS]
        news = [f"{seats.deed(a)}: {seats.did(w, me, a)}" for a in acts]
        looks.append({"deals": sum(a.get("do") in ("offer", "take") for a in acts), "kinds": sorted(kinds), "came": news, "reply": reply["content"], "cost": reply.get("cost") or 0})
    return {"seed": seed, "seat": me, "way": way, "time": i, "looks": looks, "hours left": round(w.seats[me].hours, 2)}


def judge(rows, draws=4000, ways=WAYS):
    """Does it try more deals when they are quick, more surely than chance would have it, and by more than other words move it?"""
    by, luck = {}, random.Random(1)
    for r in rows:
        deals = [x["deals"] for x in r["looks"] if x["deals"] is not None]
        if deals:
            by.setdefault((r["seed"], r["seat"]), {}).setdefault(r["way"], []).append(mean(deals))
    by = [x for x in by.values() if len(x) == len(ways)]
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

    quick, chance = moved("quick")
    if "other words" not in ways:
        return {"seats": len(by), "deals a look": mean(mean(x["slow"]) for x in by), "quick": quick, "by chance": chance, "plays": quick > 0 and chance < CHANCE}
    words, chance_words = moved("other words")
    return {"seats": len(by), "deals a look": mean(mean(x["slow"]) for x in by), "quick": quick, "by chance": chance, "other words": words, "words by chance": chance_words, "plays": quick > 0 and chance < CHANCE and quick > abs(words)}


def ask(asker, evenings, times=TIMES, seed=SEED, ways=WAYS, agents=False, wide=WIDE):
    jobs = [(me, way, i) for me in evenings for way in ways for i in range(times)]
    random.Random(1).shuffle(jobs)
    rows = []
    with ThreadPoolExecutor(wide) as pool:
        for part in (jobs[:WIDE], jobs[WIDE:]):
            rows += pool.map(lambda j: run(asker, evenings[j[0]], *j, seed, agents), part)
            looks = [x["deals"] for r in rows for x in r["looks"]]
            if len(rows) < len(jobs) and sum(x is None for x in looks) * 3 > len(looks):
                raise wording.Silent(f"{sum(x is None for x in looks)} of the first {len(looks)} answers cannot be read")
    return sorted(rows, key=lambda r: (r["seat"], r["way"], r["time"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--spend-approved", action="store_true")
    parser.add_argument("--cap", type=float, help="dollars, for all models together")
    parser.add_argument("--models", nargs="+")
    parser.add_argument("--times", type=int, default=TIMES)
    parser.add_argument("--short", action="store_true", help="the test for stronger models")
    parser.add_argument("--wide", type=int, default=WIDE, help="so many are asked at once: fewer for a host that turns many away")
    parser.add_argument("--save", type=Path)
    parser.add_argument("--read", type=Path, help="judge saved answers again; asks nobody")
    a = parser.parse_args()
    if a.read:
        rows = json.loads(a.read.read_text())
        for m in dict.fromkeys(r["model"] for r in rows):
            mine = [r for r in rows if r["model"] == m]
            print(m, json.dumps(judge(mine, ways={r["way"] for r in mine})))
        return
    if not a.dry and not (a.spend_approved and a.cap):
        raise SystemExit("This spends money: add --cap and --spend-approved, or --dry")
    if not a.dry and subprocess.check_output(["git", "status", "--porcelain", "--", *wording.SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    from scripts.swarm.native import model_screen

    if a.short:
        from scripts.swarm.transition import live

        models, seed, times, ways, out, voice = live.MODELS, 3, 2, SHORT, OUT.parent / "noticing_short", live.Voice
    else:
        models, seed, times, ways, out, voice = MODELS, SEED, a.times, WAYS, OUT, wording.Brief
    names = [m for m in a.models or models if m in models]
    model_screen.MORE.update({f"noticing {name}": where[:2] for name, where in models.items()})
    who = [n for n, s in inherited(seed).seats.items() if s.nation in wording.NATIONS]
    with ThreadPoolExecutor(4) as pool:
        evenings = dict(zip(who, pool.map(lambda me: wording.evening(seed, me), who), strict=True))
    looks = len(who) * len(ways) * times * LOOKS
    size = mean(len(json.dumps(payload(before(w, "slow", a.short), me, "slow", ""))) for me, w in evenings.items())
    print(f"{looks} looks for each model, about {size:.0f} characters each")
    if a.dry:
        for name in names:
            h = model_screen.host(f"noticing {name}")
            low, high = ((size / 3.5 * h.price_in + out * h.price_out) * looks / 1e6 for out in (1000, wording.REPLY))
            print(f"{name}: about ${low:.3f}, at most ${high:.3f}")
        return
    out.mkdir(parents=True, exist_ok=True)
    ledger, all_ = hosted.Ledger(out / "ledger.jsonl", a.cap), []
    for name in names:
        asker = voice(name, ledger, out / name, host=model_screen.host(f"noticing {name}"))
        asker.effort = models[name][2]
        try:
            rows = ask(asker, evenings, times, seed, ways, a.short, a.wide)
        except (hosted.OverBudget, hosted.Refused, wording.Silent) as e:
            print(f"{name}: stopped, {e}")
            continue
        cost, unread = sum(x.pop("cost") for r in rows for x in r["looks"]), sum(x["deals"] is None for r in rows for x in r["looks"])
        all_ += [{"model": name, **r} for r in rows]
        print(json.dumps({"model": name, **judge(rows, ways=ways), "unread": unread, "cost": round(cost, 4)}), flush=True)
        if a.save:
            a.save.write_text(json.dumps(all_, indent=1))


if __name__ == "__main__":
    main()
