"""The first morning (docs/plans/valley.md). Twenty days have gone before, played by scripts that stand in for people, with dear words.
They leave jobs, loans, a share and deposits behind, with somebody's name under each. Every version starts from that same morning.

    python -m scripts.swarm.valley.first --seed 1      # what agents find
"""

import argparse

from scripts.swarm.valley import lines as L
from scripts.swarm.valley.game import CHEAP, DEAR, MOST, Valley
from scripts.swarm.valley.ground import LUMP
from scripts.swarm.valley.players import Script, Style, Town

BEFORE = 20
HUNGRY = 16.0  # how many times what it needs a household can eat where more is worth having for longer. With 4 times, whoever ran a field had enough within weeks
LEAST = 10.0  # grain that everybody has at least on the first morning. The scripts left somebody with next to nothing in 29 of 32 valleys, and whoever has nothing cannot pay for a word
VERSIONS = {"dear": (DEAR, False), "cheap": (CHEAP, False), "cheap and flat": (CHEAP, True)}
WAYS = {"word": ("dear", "cheap"), "need": ("lean", "plenty"), "start": ("big", "small"), "promises": ("kept", "loose"), "past": ("old", "bare"), "people": ("x1", "x2", "x4", "x8"), "looks": ("daily", "waits"), "projects": ("plain", "vast"), "grounds": ("steady", "turning"), "stores": ("mixed", "apart", "together"), "table": ("full", "hungry"), "pits": ("narrow", "wide")}  # what can differ; the first of each is how it was
PEOPLE = Style("keep", "pool", most=1)  # one farm has got as far as an engine, and it is not paid off


def papers(s):
    """What people had agreed on before we look: Dean's field is Cora's, Lark has a part in what
    Cleo sells, and three keep coin with Nye."""
    (cleo, dean), (cora, lark), nye = s.farms, s.savers, s.bank
    lower = s.houses[dean]
    s.pact(dean, [(dean, f"the {lower}", cora), (cora, "9 coin", dean)], cora)
    s.pact(dean, [(cora, f"the {lower} until day 200", dean), (dean, "5 coin", cora, "every day from 1 to 200")], cora)
    s.pact(lark, [(lark, "60 coin", cleo), (cleo, f"0.15*sold('{cleo}') coin", lark, "every 5 days from 5")], cleo, ends=(lark,))
    for n, q in ((cora, 60), (s.trader, 30), (s.hands[2], 8)):
        rows = [{"who": n, "gives": f"{q} coin", "to": nye}, {"who": nye, "gives": "min(asked(2), paid(1) - paid(2)) coin", "to": n, "when": "every day from 2 to 200", "asks": n}, {"who": nye, "gives": "0.02*(paid(1) - paid(2)) coin", "to": n, "when": "every 10 days from 10 to 200"}]
        s.g.sign(nye, s.g.offer(n, rows).n)


def terms(version):
    """What a world is like, from words such as "cheap plenty small". What is not said is as it was: lean, big, kept, old.
    bare: no scripts have lived there, so there is no engine, no deal and no news, and people have what they start with."""
    if version in VERSIONS:
        return dict(zip(("word", "flat"), VERSIONS[version], strict=True))
    said = version.split()
    if not said or said[0] not in WAYS["word"] or len(set(said)) != len(said) or any(sum(x in said for x in some) > 1 for some in WAYS.values()) or set(said) - {x for two in WAYS.values() for x in two}:
        raise ValueError(version)
    return {"word": VERSIONS[said[0]][0], "need": 0.5 if "plenty" in said else 1.0, "lump": 1 if "small" in said else LUMP, "loose": "loose" in said, "bare": (BEFORE + 1) * ("bare" in said), "patient": "waits" in said, "vast": "vast" in said, "turning": "turning" in said, "wide": "wide" in said, "most": HUNGRY if "hungry" in said else MOST, "stores": next((x for x in ("apart", "together") if x in said), "")}


def morning(seed, version="dear"):
    """The scripts are given back too, so that some can go on as people did."""
    many = next((int(x[1:]) for x in version.split() if x in WAYS["people"]), 1)
    s, how = Town(Valley(seed, DEAR, False, many), PEOPLE) if many > 1 else Script(Valley(seed, DEAR), PEOPLE), terms(version)
    for one in s.all if many > 1 else [s]:
        one.taught = s.g.lore
        if not how.get("bare"):
            papers(one)
    for _ in range(0 if how.get("bare") else BEFORE):
        s.day()
    s.g.turn(least=LEAST, **how)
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
