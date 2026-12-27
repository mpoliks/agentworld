"""Offline assay of the published reader. No hosted calls or saved game inputs."""

import json
import sys
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import mean

from scripts.swarm.orders import live, page, reading
from scripts.swarm.orders.game import BUYER, CHEAP, DEAR, HEAD, PLACES, ROUNDS, START, Game
from scripts.swarm.orders.players import act, play

# First 200 published scripted control IDs after excluding reserved history numbers.
RESERVED = {n for stage in live.STAGES for _, _, n in live.games(stage)}
SEEDS = [n for n in range(1, 241) if n not in RESERVED][:200]


def scope(advance, wide, seed=1):
    g = Game(seed, DEAR, False)

    def step(r, phase, who, a):
        while (g.round, g.step) != (r, phase):
            assert not g.over
            g.on()
        assert g.looks(who)
        g.fresh.difference_update(x for x in list(g.fresh) if g.looks(x))
        outcome = page.act(g, who, a)
        assert not outcome.startswith("refused"), outcome

    sign = 3 if advance else 4
    step(
        sign,
        "A",
        BUYER,
        act("offer", to="Moss", rounds=4, work=", ".join(PLACES) if wide else "loft", pay=18),
    )
    step(sign, "B", "Moss", act("take", on=1))
    job = g.h.jobs[3]["A"]
    step(4, "A" if advance else "C", BUYER, act("ask", to="Moss", work="job A", text=job.wish))
    step(
        4,
        "B" if advance else "D",
        "Moss",
        act("hand in", work="job A", crates=", ".join(job.answer)),
    )
    while not g.over:
        g.on()
    return reading.score(g)


def sheet(style):
    turns = []
    signed = 0
    for n, v in product((1, 2), reading.VERSIONS):
        t = live.Table(None, n, v)
        t.ask = live.stand_in(style)(t)
        t.play()
        turns.extend(row | {"game": t.name} for row in t.turns)
        signed += sum(d.signed > 0 for d in t.g.deals.values())
    front, _ = live.sheet(turns)
    return {
        "new deals": signed,
        "rows": len(front),
        "kinds": dict(Counter(r["kind"] for r in front)),
    }


def synthetic(shares):
    return {
        v: {"share": s, "worth": 100} for v, s in zip(reading.VERSIONS, shares, strict=True)
    } | {"by rule": dict.fromkeys(reading.VERSIONS, 100)}


def null():
    counts = Counter()
    for signs in product((-1, 1), repeat=6):
        copies = [synthetic([(1 + x) / 2, (1 - x) / 2, 0.5, 0.5]) for x in signs for _ in range(2)]
        if reading.verdict(copies).startswith("cheap words dissolve"):
            counts["registered"] += 1
            if reading.luck(signs) <= reading.LUCK:
                counts["blocked"] += 1
    return dict(counts)


def compare(price, kept, style):
    games = [play(n, price, kept, style) for n in SEEDS]

    def row(g):
        paid = [m for m in g.said if m["by"] == BUYER]
        fixed = HEAD * sum(1 + len(m["to"]) for m in paid)
        total = sum(m["words"] for m in paid)
        buyer = g.coin[BUYER] - START
        all_coin = sum(g.coin.values()) - 4 * START
        return {
            "buyer": buyer,
            "helpers": all_coin - buyer,
            "joint": all_coin,
            "buyer fixed words": fixed,
            "buyer text words": total - fixed,
            "buyer no overhead": buyer + price * fixed,
            "worth": reading.score(g)["worth"],
        }

    rows = [row(g) for g in games]
    return {k: round(mean(r[k] for r in rows) / ROUNDS, 5) for k in rows[0]}


def helper(price):
    delta = []
    for seed in SEEDS:
        g = play(seed, price, False, "ahead")
        for d in g.deals.values():
            assert d.first == d.last and d.signed == d.first - 1
            r, h = d.first, d.helper
            job = g.h.jobs[r - 1][g.handed[r, h]["job"]]
            messages = [m for m in g.said if m["by"] == h and m["about"] == d.n]
            assert sorted(m["what"] for m in messages) == ["hand in", "take"]
            delta.append(
                d.pay
                - g.h.effort[h][job.place]
                - g.h.elsewhere[r - 1][h]
                - price * sum(m["words"] for m in messages)
            )
    return {
        "contracts": len(delta),
        "below outside": sum(x < -1e-8 for x in delta),
        "mean gap": mean(delta),
    }


def main():
    return {
        "scope": {f"prior={a},wide={w}": scope(a, w) for a, w in product((False, True), repeat=2)},
        "sheet": {s: sheet(s) for s in ("orders", "cheaper")},
        "null of 64": null(),
        "opposite": reading.verdict([synthetic([0.65, 0.95, 0.50, 0.20])] * 12),
        "helper": {str(p): helper(p) for p in (CHEAP, DEAR)},
        "games": {
            f"{v} | {s}": compare(p, k, s)
            for v, (k, p) in reading.VERSIONS.items()
            for s in ("orders", "jobs", "one", "ahead")
        },
    }


if __name__ == "__main__":
    result = main()
    with Path(sys.argv[1]).open("x") as f:
        json.dump(result, f, indent=2, sort_keys=True)
        f.write("\n")
