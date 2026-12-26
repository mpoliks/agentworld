"""Exploratory forecast interventions, one CPU, no changes to world logs."""

import copy
import csv
import math
import sys
from dataclasses import replace
from pathlib import Path
from statistics import mean
from unittest.mock import patch

from scripts.swarm.transition.pair import COSTS, STYLES, Governor, day, inherited, seat
from scripts.swarm.transition.players import DEAL, Player

POLICIES = ("original", "writing", "private", "joint")
BASE = Player.keeps


def forecasts(p, lots, place):
    w = p.w
    c = w.costs
    assert c.each
    a = c.at("hours")
    b = c.at("credit")
    d = math.ceil(lots / 3)
    hour = p.rate("hours") / p.rate("grain")
    mind = DEAL * p.style.thinks if w.minds else 0
    out = {"original": BASE(p, lots, place)}
    for arm in POLICIES[1:]:
        daily = a * (c.post + lots * c.sign * (2 if arm == "joint" else 1))
        writing = d * c.sign * (b + (a if arm == "joint" else 0))
        thinking = mind * (1 if arm == "private" else 1 + d)
        out[arm] = (
            (daily + writing) / w.bond + c.direct * c.lead() * lots**2
        ) * hour + thinking / w.bond <= daily * hour + thinking
    return out


def play(seed, price, arm, days=160):
    w = copy.deepcopy(inherited(seed))
    w.costs = COSTS[price]
    w.take_over()
    start = w.day
    players = seat(w, replace(STYLES["weighs"], moves=0.0))
    governors = [Governor(w, n) for n in w.place]
    observations = []

    def decide(p, lots, place):
        votes = forecasts(p, lots, place)
        observations.append((w.day - start + 1, votes))
        return votes[arm]

    with patch.object(Player, "keeps", decide):
        for _ in range(days):
            day(w, players, governors=governors)
    for lo, hi in [(11, 35), (136, 160), (11, 160)]:
        if hi > days:
            continue
        rows = [x for x in w.days if lo <= x["day"] - start + 1 <= hi]
        assert len(rows) == hi - lo + 1

        def avg(k, rows=rows):
            return mean(x.get(k, 0) for x in rows)

        jobs = avg("hours of the employed")
        hired = jobs + avg("hours by the day")
        v = [x for t, x in observations if lo <= t <= hi]
        # Welfare reads through the final day. Limit the view without mutating w.
        view = copy.copy(w)
        view.days = rows
        yield dict(
            seed=seed,
            price=price,
            arm=arm,
            first=lo,
            last=hi,
            share=jobs / hired if hired else None,
            hired=hired,
            harvest=avg("harvested"),
            welfare=view.welfare(start + lo - 1)["welfare"],
            firms=avg("firms apart"),
            looks=len(v),
            **{f"diff_{m}": sum(x[m] != x["original"] for x in v) for m in POLICIES[1:]},
        )


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=True)
    for seed in range(int(sys.argv[2]), int(sys.argv[3]) + 1):
        dest = root / f"{seed}.csv"
        if dest.exists():
            continue
        rows = [r for price in COSTS for m in POLICIES for r in play(seed, price, m)]
        with dest.with_suffix(".tmp").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        dest.with_suffix(".tmp").rename(dest)
        print(seed, flush=True)
