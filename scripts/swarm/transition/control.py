"""Could the noticing test have caught anybody, and what decides here whether firms last? (docs/plans/transition.md)

    python -m scripts.swarm.transition.control --save outputs/transition/noticing_control.json
    python -m scripts.swarm.transition.control --firms --save outputs/transition/firms_control.json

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
from scripts.swarm.transition.world import AGENTS, LAYERS

STYLES = {"people": players.PEOPLE, "direct": players.DIRECT, "open": players.OPEN}
FIRMS = {f"hiring {h}, directing {d}": (h, d) for h in (1.0, 0.5, 0.2) for d in (1.0, 0.3, 0.01)}  # the part of hiring that stays costly, and what is left of the cost of directing people
COSTS.update({k: replace(AGENTS, command=d, layers={**LAYERS, "hours": (h, 1.0)}) for k, (h, d) in FIRMS.items()})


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
    parser.add_argument("--save", type=Path)
    a = parser.parse_args()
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
