"""Independent, fixed-build controls and exact ex ante choices. No model calls."""

import csv
import json
import sys
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from itertools import product
from math import comb, sqrt
from pathlib import Path
from random import Random
from statistics import mean, stdev

RULES = ("open", "priority", "closed")


def mass(n, x, p):
    return comb(n, x) * p**x * (1 - p) ** (n - x)


@cache
def allocation(k, c, p, rule):
    members = others = Q(0)
    for a, b in product(range(k + 1), range(9 - k)):
        weight = mass(k, a, p) * mass(8 - k, b, p)
        total = min(a + b, c)
        m = Q(a * total, max(1, a + b)) if rule == "open" else min(a, c)
        members += weight * m
        others += weight * (0 if rule == "closed" else total - m)
    return members, others


def cell(k, c, p, f, admin, premium):
    rows = {}
    for rule in RULES:
        m, o = allocation(k, c, p, rule)
        cost = f + admin * (rule != "open") + premium * (rule == "priority")
        rows[rule] = {
            "threshold": m - cost + f,
            "finance": m > cost,
            "each": (m - cost) / k,
            "benefit": m + o - cost,
            "idle": c - m - o,
            "missed": rows["open"]["others"] - o if rows else 0,
            "others": o,
            "share": m / (m + o),
        }
    feasible = [r for r in RULES if rows[r]["finance"]]

    def choice(metric):
        return max(feasible, key=lambda r: rows[r][metric], default="none")

    return rows, choice("each"), choice("benefit")


def series(seed, rotate):
    got = {r: [0] * 8 for r in RULES}
    cost = {r: [0.0] * 8 for r in RULES}
    halfway = {}
    for day in range(1, 101):

        def rng(label, day=day):
            return Random(f"h6-property-v1/{seed}/{day}/{label}")

        group = set(rng("group", day if rotate else 1).sample(range(8), 4))
        demand = rng("demand")
        queue = [i for i in range(8) if demand.random() < 0.5]
        rng("queue").shuffle(queue)
        inside = [i for i in queue if i in group]
        for rule, requests in zip(
            RULES, [queue, inside + [i for i in queue if i not in group], inside], strict=True
        ):
            for i in requests[:2]:
                got[rule][i] += 1
            for i in group:
                cost[rule][i] += (0.75 + 0.125 * (rule != "open")) / 4
            if day == 50:
                halfway[rule] = [got[rule][i] - cost[rule][i] for i in range(8)]
    out = {}
    for r, x in got.items():
        net = [x[i] - cost[r][i] for i in range(8)]
        out[r] = {
            "hhi": sum((v / sum(x)) ** 2 for v in x) if sum(x) else None,
            "loss_fraction": mean(a < 0 and b < 0 for a, b in zip(net, halfway[r], strict=True)),
            "lowest": min(net),
            "highest": max(net),
            "per_person": mean(net),
            "net": net,
        }
    return out


def estimate(xs):
    return [round(mean(xs), 6), round(stdev(xs) / sqrt(len(xs)), 6)]


def histories(rotate):
    reps = [series(i, rotate) for i in range(128)]

    def describe(a, b=None):
        return {
            k: estimate([h[a][k] - (h[b][k] if b else 0) for h in reps])
            for k in reps[0][a]
            if k != "net"
        }

    return {
        **{r: describe(r) for r in RULES},
        "closed_minus_priority": describe("closed", "priority"),
        "priority_minus_open": describe("priority", "open"),
        "example_net_history_0": {r: reps[0][r]["net"] for r in RULES},
    }


def grid(folder):
    counts = {}
    with (folder / "grid.csv").open("x") as file:
        writer = csv.writer(file, lineterminator="\n")
        for admin, premium in [(0, 0), (Q(1, 8), 0), (Q(1, 8), Q(1, 8))]:
            n = Counter()
            for k, c, p, f in product(
                (2, 4, 6, 8),
                (1, 2, 4, 8),
                (Q(1, 4), Q(1, 2), Q(3, 4)),
                (Q(1, 4), Q(3, 4), Q(3, 2), Q(5, 2)),
            ):
                rows, private, social = cell(k, c, p, f, admin, premium)
                if not counts and not n:
                    writer.writerow(
                        [
                            "admin",
                            "premium",
                            "k",
                            "capacity",
                            "p",
                            "F",
                            "private",
                            "social",
                            "rule",
                            *rows["open"],
                        ]
                    )
                for r, row in rows.items():
                    writer.writerow([admin, premium, k, c, p, f, private, social, r, *row.values()])
                n[private] += 1
                n["managed_only"] += private != "none" and not rows["open"]["finance"]
                n["different_choices"] += private != social
                n["strict_social_loss"] += (
                    private != social and rows[private]["benefit"] < rows[social]["benefit"]
                )
                n["only_closed_finances"] += (
                    private == "closed"
                    and not rows["priority"]["finance"]
                    and not rows["open"]["finance"]
                )
            counts[f"{admin},{premium}"] = n
    return counts


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir()
    result = {"choices": grid(folder), "fixed": histories(False), "rotate": histories(True)}
    (folder / "results.json").write_text(json.dumps(result, indent=2) + "\n")
