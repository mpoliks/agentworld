"""The first morning (docs/plans/valley.md). Twenty days have gone before, played by scripts that stand in for people, with dear words.
They leave jobs, loans, a share and deposits behind, with somebody's name under each. Every version starts from that same morning.

    python -m scripts.swarm.valley.first --seed 1      # what agents find
"""

import argparse

from scripts.swarm.valley import lines as L
from scripts.swarm.valley.game import CHEAP, DEAR, Valley
from scripts.swarm.valley.players import Script, Style

BEFORE = 20
LEAST = 10.0  # grain that everybody has at least on the first morning. The scripts left somebody with next to nothing in 29 of 32 valleys, and whoever has nothing cannot pay for a word
VERSIONS = {"dear": (DEAR, False), "cheap": (CHEAP, False), "cheap and flat": (CHEAP, True)}
PEOPLE = Style("keep", "pool", most=1)  # one farm has got as far as an engine, and it is not paid off


def papers(s):
    """What people had agreed on before we look: Dean's field is Cora's, Lark has a part in what
    Cleo sells, and three keep coin with Nye."""
    s.pact("Dean", [("Dean", "the lower field", "Cora"), ("Cora", "9 coin", "Dean")], "Cora")
    s.pact("Dean", [("Cora", "the lower field until day 200", "Dean"), ("Dean", "5 coin", "Cora", "every day from 1 to 200")], "Cora")
    s.pact("Lark", [("Lark", "60 coin", "Cleo"), ("Cleo", "0.15*sold('Cleo') coin", "Lark", "every 5 days from 5")], "Cleo", ends=("Lark",))
    for n, q in (("Cora", 60), ("Penn", 30), ("Hale", 8)):
        rows = [{"who": n, "gives": f"{q} coin", "to": "Nye"}, {"who": "Nye", "gives": "min(asked(2), paid(1) - paid(2)) coin", "to": n, "when": "every day from 2 to 200", "asks": n}, {"who": "Nye", "gives": "0.02*(paid(1) - paid(2)) coin", "to": n, "when": "every 10 days from 10 to 200"}]
        s.g.sign("Nye", s.g.offer(n, rows).n)


def morning(seed, version="dear"):
    """The scripts are given back too, so that some can go on as people did."""
    s = Script(Valley(seed, DEAR), PEOPLE)
    s.taught = s.g.lore
    papers(s)
    for _ in range(BEFORE):
        s.day()
    s.g.turn(*VERSIONS[version], LEAST)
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
