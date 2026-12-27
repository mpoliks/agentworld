"""The first morning (docs/plans/valley.md). Forty days have gone before, played by scripts that stand in for people, with dear words.
They leave jobs, loans, a share and deposits behind, with somebody's name under each. Every version starts from that same morning.

    python -m scripts.swarm.valley.first --seed 1      # what agents find
"""

import argparse

from scripts.swarm.valley import lines as L
from scripts.swarm.valley.game import CHEAP, DEAR, Valley
from scripts.swarm.valley.lines import Refused
from scripts.swarm.valley.players import Script, Style

BEFORE = 40
VERSIONS = {"dear": (DEAR, False), "cheap": (CHEAP, False), "cheap and flat": (CHEAP, True)}
PEOPLE = Style("keep", "pool")


def papers(s):
    """What people had agreed on before we look: Wren sold Lark a part in what the workshop sells, and three keep coin with Nye."""
    s.pact("Lark", [("Lark", "40 coin", "Wren"), ("Wren", "0.1*sold('Wren') coin", "Lark", "every 5 days from 5")], "Wren")
    for n, q in (("Cora", 30), ("Penn", 20), ("Hale", 8)):
        try:
            rows = [{"who": n, "gives": f"{q} coin", "to": "Nye"}, {"who": "Nye", "gives": f"{q} coin", "to": n, "when": "once from 2 to 200", "asks": n}, {"who": "Nye", "gives": f"{q * 0.02:g} coin", "to": n, "when": "every 10 days from 10", "if": "not done(2)"}]
            s.g.sign("Nye", s.g.offer(n, rows).n)
        except Refused:
            pass


def morning(seed, version="dear"):
    """The scripts are given back too, so that some can go on as people did."""
    s = Script(Valley(seed, DEAR), PEOPLE)
    papers(s)
    for _ in range(BEFORE):
        s.day()
    s.g.turn(*VERSIONS[version])
    return s


def alive(g):
    return {n: d for n, d in g.deals.items() if d.alive(g.day)}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--seed", type=int, default=1)
    a = a.parse_args()
    g = morning(a.seed).g
    print(f"day {g.day}")
    for n, seat in g.seats.items():
        has = ", ".join(f"{v:.0f} {k}" for k, v in g.stocks[n].items() if v >= 0.5)
        things = ", ".join(f"{t.shape} {t.n} ({t.size:.0f} {t.stuff})" for t in g.things.values() if t.owner == n)
        print(f"{n:5} {seat.kind:9} {has}" + (f" | {things}" if things else ""))
    for n, d in alive(g).items():
        print(f"deal {n}, day {d.born}:", " ".join(f"{k}. {L.says(x)}" for k, x in enumerate(d.lines, 1)))


if __name__ == "__main__":
    main()
