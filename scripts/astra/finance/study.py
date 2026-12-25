"""Access finance. Exact rational arithmetic for choices, cash in 32nds for histories."""

import json
import sys
from fractions import Fraction as Q
from functools import cache
from itertools import product
from math import sqrt
from pathlib import Path
from random import Random
from statistics import mean, stdev

from scripts.astra.property.coalition import cell, mass

L = Q(1, 8)
POLICIES = ("closed", "recover", "private")


def grid():
    rows = []
    for k, c, p, f in product(
        (2, 4, 6, 8),
        (1, 2, 4, 8),
        (Q(1, 4), Q(1, 2), Q(3, 4)),
        (Q(1, 4), Q(3, 4), Q(3, 2), Q(5, 2)),
    ):
        rules, base, _ = cell(k, c, p, f, L, L)
        assert base != "priority"
        s = rules["priority"]["others"]
        for policy in ("recover", "private"):
            t = (L / s if s > L else None) if policy == "recover" else Q(7, 8)
            options = {"open": rules["open"]["each"] * k}
            if t is not None:
                options["paid"] = rules["priority"]["each"] * k + t * s
            options["closed"] = rules["closed"]["each"] * k
            best = max(options, key=options.get)
            choice = best if options[best] > 0 else "none"
            welfare = {r: x["benefit"] for r, x in rules.items()} | {
                "none": 0,
                "paid": rules["priority"]["benefit"],
            }
            rows.append(
                [
                    k,
                    c,
                    str(p),
                    str(f),
                    policy,
                    base,
                    choice,
                    str(t) if choice == "paid" else "",
                    str(t * s - L if choice == "paid" else 0),
                    str(welfare[choice] - welfare[base]),
                ]
            )
    return rows


@cache
def spare(c, n):
    return sum(
        mass(4, a, Q(1, 2)) * mass(n, b, Q(1, 2)) * min(b, max(0, c - a))
        for a in range(5)
        for b in range(n + 1)
    )


@cache
def fee(policy, c, budgets):
    if policy == "closed":
        return 0
    choices = []
    for t in range(4, 29, 4):
        expected = t * spare(c, sum(x >= t for x in budgets))
        if expected >= 4:
            if policy == "recover":
                return t
            choices.append((expected, -t))
    return -max(choices)[1] if choices else 0


def shocks(seed):
    def rng(d, channel):
        return Random(f"aw-fee-v1/{seed}/{d}/{channel}")

    days = []
    for d in range(1, 101):
        r = rng(d, "demand")
        days.append(
            (
                rng(d, "invest").sample(range(8), 8),
                rng(d, "order").sample(range(8), 8),
                [r.random() < 0.5 for _ in range(8)],
            )
        )
    return rng(0, "tie").sample(range(8), 8), days


def history(draws, c, policy, credit, save=False):
    tie, days = draws
    cash = [32] * 8
    services = [0] * 8
    invested = [0] * 8
    trace = []
    skips = cost = fees = releases = outside = requests = excluded = solvent = 0
    for d, (rank, queue, demand) in enumerate(days, 1):
        cash = [x + 4 for x in cash]
        candidates = [i for i in rank if credit or cash[i] >= 8]
        solvent += len(candidates)
        if len(candidates) < 4:
            skips += 1
            requests += sum(demand)
            if d == 50:
                early = invested.copy()
                leaders = sorted(tie, key=lambda i: -early[i])[:2]
            if save:
                trace.append([d, [], 0, [], [], cash.copy()])
            continue
        members = set(candidates[:4])
        guests = [i for i in queue if i not in members]
        budgets = tuple(sorted(28 if credit else min(28, cash[i]) for i in guests))
        t = fee(policy, c, budgets)
        bill = 32 if t else 28
        inside = [i for i in queue if i in members and demand[i]][:c]
        asks = [i for i in guests if demand[i]]
        can = [i for i in asks if t and (credit or cash[i] >= t)]
        buyers = can[: c - len(inside)]
        requests += len(asks)
        if t:
            excluded += len(asks) - len(can)
        outside += len(buyers)
        fees += t * len(buyers)
        cost += bill
        releases += int(t > 0)
        for i in members:
            invested[i] += 1
            cash[i] += (t * len(buyers) - bill) // 4
        for i in buyers:
            cash[i] -= t
        for i in inside + buyers:
            services[i] += 1
        assert sum(cash) == 256 + 32 * d - cost and (credit or min(cash) >= 0)
        if d == 50:
            early = invested.copy()
            leaders = sorted(tie, key=lambda i: -early[i])[:2]
        if save:
            trace.append([d, sorted(members), t, inside, buyers, cash.copy()])
    late = [x - y for x, y in zip(invested, early, strict=True)]
    net = [services[i] + cash[i] / 32 - 1 - 12.5 for i in range(8)]
    assert sum(net) == sum(services) - cost / 32
    stats = {
        "skipped": skips,
        "persistence": sum(late[i] for i in leaders) / sum(late),
        "hhi": sum((x / sum(invested)) ** 2 for x in invested),
        "eligibility": solvent / 800,
        "service": sum(services),
        "outside": outside,
        "access": outside / requests if requests else 0,
        "unaffordable": excluded,
        "release_days": releases,
        "fees": fees / 32,
        "net_receipts": (fees - 4 * releases) / 32,
        "benefit": sum(net),
        "worst": min(net),
        "best": max(net),
        "negative": sum(x < 0 for x in net),
    }
    return stats, {"days": trace, "early": early, "late": late, "net": net, "leaders": leaders}


def estimate(x):
    return [round(mean(x), 6), round(stdev(x) / sqrt(len(x)), 6)]


def run(seeds, folder):
    folder.mkdir()
    data = {}
    example = {}
    for seed in seeds:
        draws = shocks(seed)
        for c, pol, credit in product([2, 4], POLICIES, [False, True]):
            key = f"{c}/{pol}/{int(credit)}"
            row, record = history(draws, c, pol, credit, seed == seeds[0])
            data.setdefault(key, []).append(row)
            if seed == seeds[0]:
                example[key] = record

    def summarize(a, b=None):
        return {
            k: estimate([x[k] - (data[b][i][k] if b else 0) for i, x in enumerate(data[a])])
            for k in data[a][0]
        }

    output = {key: summarize(key) for key in data}
    for c in [2, 4]:
        for a, b in [
            ("private/0", "recover/0"),
            ("private/0", "private/1"),
            ("recover/0", "recover/1"),
            ("private/0", "closed/0"),
        ]:
            output[f"{c}/{a} minus {b}"] = summarize(f"{c}/{a}", f"{c}/{b}")
    for name, obj in [("summary", output), ("example", example), ("grid", grid())]:
        (folder / f"{name}.json").write_text(json.dumps(obj, indent=2) + "\n")


if __name__ == "__main__":
    run({"dev": range(16), "held": range(100, 356)}[sys.argv[1]], Path(sys.argv[2]))
