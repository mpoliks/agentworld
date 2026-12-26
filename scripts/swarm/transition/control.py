"""Could the noticing test have caught anybody, and what decides here whether firms last? (docs/plans/transition.md)

    python -m scripts.swarm.transition.control --save outputs/transition/noticing_control.json
    python -m scripts.swarm.transition.control --firms --save outputs/transition/firms_control.json
    python -m scripts.swarm.transition.control --even --save outputs/transition/even_control.json

The scripted players sit it, in the evenings that the models were shown. Over a whole history their economy comes out
differently when words are cheap. If the test does not tell their evenings apart, it says nothing about models. Asks nobody.
"""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from statistics import mean

from scripts.swarm.transition import noticing, players, wording
from scripts.swarm.transition.nations import COSTS, inherited, play
from scripts.swarm.transition.world import AGENTS, LAYERS, THOUGHT

STYLES = {"people": players.PEOPLE, "direct": players.DIRECT, "open": players.OPEN}
FIRMS = {f"hiring {h}, directing {d}": (h, d) for h in (1.0, 0.5, 0.2) for d in (1.0, 0.3, 0.01)}  # the part of hiring that stays costly, and what is left of the cost of directing people
COSTS.update({k: replace(AGENTS, command=d, layers={**LAYERS, "hours": (h, 1.0)}) for k, (h, d) in FIRMS.items()})

LED = {f"own, led {x}": x for x in (0.1, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0)}  # of directing people, the part that is being there
COSTS.update({k: replace(THOUGHT, led=x) for k, x in LED.items()})
WORLDS = [("people", "today, even"), ("weighs", "today, even"), ("weighs tower", "today, even"), ("kept", "own"), ("spot", "own"), ("weighs", "own"), ("weighs tower", "own"), ("weighs", "own", 0.25), ("weighs", "own", 4.0)]  # style, costs, how dear thinking is


def counting(do, me, n):
    def counted(who, *a, **k):
        n["tried"] += who == me
        got = do(who, *a, **k)
        n["through"] += who == me
        return got

    return counted


def firms(save):
    """Whole histories of players that keep people on, or hire by the day, whichever takes less time."""
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(play, [(seed, "direct", k, "steady", False) for k in FIRMS for seed in (1, 2)]))
    for k in FIRMS:
        print(k, "| of hired work, done by people who are kept on:", [round(r["in firms"], 2) for r in rows if r["costs"] == k])
    if save:
        save.write_text(json.dumps([{k: r[k] for k in ("seed", "style", "costs", "in firms", "welfare", "harvest")} for r in rows], indent=1))


def even(save):
    """Does a world without a thumb on the scale go either way? By players that weigh keeping people on against finding them anew."""
    jobs = [("weighs", k, 1.0, seed) for k in LED for seed in (1, 2)]
    jobs += [(style, costs, *(thinks or ([1.0] if costs == "own" else [])), seed) for style, costs, *thinks in WORLDS for seed in range(3, 9)]
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(play, [(seed, style, costs, "steady", False, *thinks) for style, costs, *thinks, seed in jobs]))
    for what in dict.fromkeys(j[:-1] for j in jobs):
        x = [r for r, j in zip(rows, jobs, strict=True) if j[:-1] == what]
        print(*what, "|", {k: round(mean(r[k] for r in x), 2) for k in ("in firms", "layers", "claims", "time on deals", "welfare")}, "in firms:", [round(r["in firms"], 2) for r in x])
    if save:
        save.write_text(json.dumps([{k: r[k] for k in ("seed", "style", "costs", "thinks", "in firms", "layers", "claims", "time on deals", "welfare", "harvest") if k in r} for r in rows], indent=1))


def one(job):
    seed, me = job
    evening, rows = wording.evening(seed, me), []
    for name, style in STYLES.items():
        for way in noticing.SHORT:
            w, n = noticing.before(evening, way), {"tried": 0, "through": 0}
            for f in ("take", "post"):
                setattr(w, f, counting(getattr(w, f), me, n))
            p = players.Player(w, me, style)
            for look in range(noticing.LOOKS):
                p.act(min(look, 1))
            rows.append({"seed": seed, "seat": me, "style": name, "way": way, **n, "hours left": round(w.seats[me].hours, 2)})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--firms", action="store_true")
    parser.add_argument("--even", action="store_true")
    parser.add_argument("--save", type=Path)
    a = parser.parse_args()
    if a.even:
        even(a.save)
        return
    if a.firms:
        firms(a.save)
        return
    who = [n for n, s in inherited(3).seats.items() if s.nation in ("Arden", "Esk")]
    with ProcessPoolExecutor(4) as pool:
        rows = [r for x in pool.map(one, [(seed, me) for seed in (2, 3) for me in who]) for r in x]
    for seed in (2, 3):
        for name in STYLES:
            slow, quick = ([r for r in rows if (r["seed"], r["style"], r["way"]) == (seed, name, way)] for way in noticing.SHORT)
            say = {k: [round(mean(r[k] for r in x) / noticing.LOOKS, 2) for x in (slow, quick)] for k in ("tried", "through")}
            print(f"evening {seed}, {name}: a look, slow and quick:", say, "seats that tried more:", sum(q["tried"] > s["tried"] for s, q in zip(slow, quick, strict=True)), "of", len(slow))
    if a.save:
        a.save.write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
