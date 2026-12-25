"""Common-expiry controls. All internal amounts in eighths of one unit."""

import json
import sys
from itertools import product
from math import sqrt
from pathlib import Path
from random import Random
from statistics import mean, stdev

BOND = 32
PEOPLE = range(8)
TERMS = (1, 5, 20, 100)


def rng(seed, day, channel):
    return Random(f"h6-duration-v1/{seed}/{day}/{channel}")


def resell(seed, day, left, owners, cash):
    r = rng(seed, day, "urgency")
    urgent = [r.random() < 0.25 for _ in PEOPLE]
    price = BOND + left
    deals = []
    for j in rng(seed, day, "order").sample(range(4), 4):
        seller = owners[j]
        if not urgent[seller]:
            continue
        options = [i for i in PEOPLE if not urgent[i] and cash[i] >= price]
        if not options:
            continue
        buyer = rng(seed, day, f"match{j}").choice(options)
        assert (BOND + 2 * left) / 2 < price < BOND + 2 * left
        cash[buyer] -= price
        cash[seller] += price
        owners[j] = buyer
        deals.append([j, seller, buyer, price])
    return deals


def hhi(counts):
    return sum(x * x for x in counts) / sum(counts) ** 2


def simulate(seed, d, arm, save=False):
    cash = [BOND] * 8
    saved = [0] * 8
    early, late, end = ([0] * 8 for _ in range(3))
    trace = []
    sales = 0
    for day in range(1, 201):
        term = d if day <= 100 else 1
        step = (day - 1) % term + 1
        if step == 1:
            lots = [i for i in PEOPLE for _ in range(cash[i] // BOND)]
            owners = rng(seed, day, "draw").sample(lots, 4)
            if day == 1:
                initial = owners.copy()
            for i in owners:
                cash[i] -= BOND
        paid = owners.copy()
        for i in owners:
            (saved if arm == "A" else cash)[i] += 2
            (early if day <= 100 else late)[i] += 1
            if day > 180:
                end[i] += 1
        deals = []
        if arm == "C" and term > 1 and step == term // 2:
            deals = resell(seed, day, term - step, owners, cash)
            sales += len(deals)
        if step == term:
            for i in owners:
                cash[i] += BOND
        assert (
            min(cash) >= 0
            and sum(cash) + sum(saved) + (step != term) * 4 * BOND == 8 * BOND + 8 * day
        )
        if save:
            trace.append([day, paid, deals, cash.copy(), saved.copy()])
    assert sum(early) == sum(late) == 400 and sum(end) == 80
    top = sorted(rng(seed, 0, "tie").sample(range(8), 8), key=lambda i: -early[i])[:2]
    wealth = [(cash[i] + saved[i]) / 8 for i in PEOPLE]
    assert sum(wealth) == 232
    stats = {
        "share": sum(late[i] for i in top) / 400,
        "end": sum(end[i] for i in top) / 80,
        "original": sum(late[i] for i in initial) / 400,
        "early_hhi": hhi(early),
        "late_hhi": hhi(late),
        "wealth_hhi": hhi(wealth),
        "minimum": min(wealth),
        "maximum": max(wealth),
        "no_payment_late": late.count(0),
        "no_payment_ever": sum(early[i] + late[i] == 0 for i in PEOPLE),
        "sales": sales,
    }
    return stats, {"early": early, "late": late, "top": top, "wealth": wealth, "trace": trace}


def estimate(xs):
    m, se = mean(xs), stdev(xs) / sqrt(len(xs))
    return [round(x, 7) for x in [m, se, m - 1.96 * se, m + 1.96 * se]]


def run(seeds, folder):
    folder.mkdir()
    rows = {}
    examples = {}
    for seed in seeds:
        for arm, d in product("ABC", TERMS):
            k = f"{arm}{d}"
            stats, record = simulate(seed, d, arm, seed == seeds[0])
            rows.setdefault(k, []).append(stats)
            if seed == seeds[0]:
                examples[k] = record

    def report(a, b=None):
        return {
            field: estimate(
                [r[field] - (rows[b][j][field] if b else 0) for j, r in enumerate(rows[a])]
            )
            for field in rows[a][0]
        }

    results = {k: report(k) for k in rows}
    for a, b in [("B100", "B1"), ("B100", "A100")] + [(f"C{d}", f"B{d}") for d in TERMS]:
        results[f"{a}-{b}"] = report(a, b)
    for key, obj in [("summary", results), ("example", examples)]:
        (folder / f"{key}.json").write_text(
            json.dumps(obj, indent=2 if key == "summary" else None) + "\n"
        )


if __name__ == "__main__":
    run({"dev": range(16), "held": range(1000, 1256)}[sys.argv[1]], Path(sys.argv[2]))
