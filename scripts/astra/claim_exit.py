"""Finite two-stage investment with settlement expiring every task."""

import sys
from functools import lru_cache
from itertools import product
from pathlib import Path

from scripts.astra.authority_claims import EPS, best, choices, write
from scripts.astra.claims_scale import closed

PRE = ("pool", "bilateral", "flat")
POST = ("pool", "full", "flat", "bilateral", "none", "certain")


@lru_cache(None)
def line(menu, r, z):
    # Reuse only settlement and output, no delegation or operating costs.
    options = [
        x
        for x in choices(
            0.95,
            0,
            0.02,
            z=z,
            r=r,
            flat=menu in ("full", "flat", "certain"),
            size=8,
            law=(lambda p, k, z, r: (p, 0, 0)) if menu == "certain" else closed,
        )
        if x["mode"] == "self"
        and (menu in ("pool", "full", "certain") or x["form"] != "pool")
        and (menu != "none" or x["depth"] == 0)
    ]
    return best(options)[0]


def choose(s, c, h, m, installed, r, z):
    x = line(m, r, z)
    due = 0 if installed else c
    if h * (x["ce"] - s) <= due + EPS:
        return (False, "safe", 0.0, h * s, h * s, h * s, 0.0)
    return (
        True,
        x["form"],
        due,
        h * x["ce"] - due,
        h * x["net"] - due,
        h * x["production"],
        h * x["gross_claims"],
    )


def path(s, c, h, r, z):
    for pre in PRE:
        a = choose(s, c, 20, pre, False, r, z)
        for menu in POST:
            b = choose(s, c, h, menu, a[0], r, z)
            yield {
                "s": s,
                "cost": c,
                "h": h,
                "r": r,
                "z": z,
                "pre": pre,
                "installed": a[0],
                "initial": a[1],
                "initial_ce": a[3],
                "initial_net": a[4],
                "initial_claims": a[6],
                "post": menu,
                "active": b[0],
                "form": b[1],
                "paid": b[2],
                "ce": b[3],
                "net": b[4],
                "gross": b[5],
                "claims": b[6],
                "lifetime_ce": a[3] + b[3],
                "lifetime_net": a[4] + b[4],
            }


def count(r, z, h):
    stats = {
        "r": r,
        "z": z,
        "h": h,
        "cells": 0,
        "induced": 0,
        "issuer_loss": 0,
        "extra_ce": 0,
        "extra_material": 0,
        "negative_material": 0,
        "extra_vs_flat": 0,
        "less_vs_flat": 0,
        "free_catchup": 0,
        "stays_pooled": 0,
        "flat_issued": 0,
        "claim_loss": 0,
        "certain_issued": 0,
        "max_extra_ce": 0.0,
        "max_per_task": 0.0,
    }
    u, v = line("full", r, z)["ce"], line("none", r, z)["ce"]
    for i, j in product(range(850, 961), range(21)):
        s, c = i / 1000, j / 100
        stocks = [choose(s, c, 20, m, False, r, z)[0] for m in PRE]
        p, b, f = stocks
        stats["cells"] += 1
        stats["induced"] += p and not b

        def outcome(m, owned, cost=c, safe=s):
            return choose(safe, cost, h, m, owned, r, z)

        def loss(owned, idx=3, cost=c):
            return outcome("full", owned, cost)[idx] - outcome("none", owned, cost)[idx]

        full = outcome("full", p)
        stats["stays_pooled"] += full[1] == "pool"
        stats["issuer_loss"] += abs(full[3] - outcome("flat", p)[3]) > EPS
        stats["flat_issued"] += full[6] > 0
        stats["claim_loss"] += loss(p) > EPS
        stats["certain_issued"] += outcome("certain", p)[6] > 0
        delta = loss(p) - loss(b)
        material = loss(p, 4) - loss(b, 4)
        analytic = (int(p) - int(b)) * (min(c, h * max(0, u - s)) - min(c, h * max(0, v - s)))
        assert abs(delta - analytic) < 1e-8 and -EPS <= delta <= c + EPS
        stats["extra_ce"] += delta > EPS
        stats["extra_material"] += material > EPS
        stats["negative_material"] += material < -EPS
        stats["extra_vs_flat"] += loss(p) - loss(f) > EPS
        stats["less_vs_flat"] += loss(p) - loss(f) < -EPS
        stats["free_catchup"] += abs(loss(p, cost=0) - loss(b, cost=0)) > EPS
        stats["max_extra_ce"] = max(stats["max_extra_ce"], delta)
        stats["max_per_task"] = stats["max_extra_ce"] / h
    return stats


def clean(rows):
    return [{k: round(v, 10) if isinstance(v, float) else v for k, v in x.items()} for x in rows]


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir()
    horizons = (1, 5, 20, 100, 1000)
    write(
        folder / "grid.csv",
        clean(count(r, z, h) for r, z, h in product((0, 2, 4), (0, 0.5), horizons)),
    )
    write(folder / "paths.csv", clean(row for h in horizons for row in path(0.912, 0.02, h, 2, 0)))
