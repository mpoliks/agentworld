"""Scripted takeover of one firm. Plan: docs/plans/firm_scripts.md. CPU only, no model.

.venv/bin/python -m scripts.swarm.firms.study --tune --workers 10
.venv/bin/python -m scripts.swarm.firms.study --workers 10 --out outputs/firms/scripted.json
"""

import argparse
import copy
import json
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import product
from pathlib import Path
from statistics import mean, stdev, variance

from scripts.swarm.firms import managers
from scripts.swarm.firms.best import best
from scripts.swarm.firms.market import FIRMS, WAREHOUSE, Market

BEFORE = AFTER = 30
TUNE = range(860001, 860061)
TEST = range(862001, 862201)  # 861001-861200 were used by the first version
SHARES = (0.0, 0.05, 0.15, 0.20)
GRID = list(product((0.05, 0.1, 0.2, 0.36, 0.5), (0.0, 0.5, 1.0, 1.5, 2.0, 2.5), range(0, 19, 1)))


def history(seed):
    m, manager = Market(seed), managers.Original()
    for _ in range(BEFORE):
        m.open()
        m.close(manager.order(m.view()))
    return m, manager


def after(m, manager, agent=False, share=0.0):
    """Play on from a copy. With `agent`, the order goes through the ledger as an agent's order."""
    m, manager = m.fork(), copy.deepcopy(manager)
    m.may_buy, m.share = agent, share
    opening = dict(m.cash)
    for _ in range(AFTER):
        m.open()
        order = manager.order(m.view())
        if agent:  # stand-ins respect the warehouse, as a competent agent would
            space = WAREHOUSE - m.stock["M1"] - sum(m.coming["M1"])
            order = {**order, "quantity": min(order["quantity"], space)}
        m.close(order, order if agent else None)
    rows = m.log[-AFTER:]
    placed = [r["from_a"] + r["from_b"] for r in rows]
    wanted = [sum(r["customers"]) / 2 for r in rows]
    return {
        "profit": m.value() - opening["M1"],
        "firms": {f: m.value(f) - opening[f] for f in FIRMS},
        "avoidable_b": sum(r["avoidable"] for r in rows),
        "from_a": sum(r["from_a"] for r in rows),
        "from_b": sum(r["from_b"] for r in rows),
        "served": sum(sum(r["served"]) for r in rows) / sum(sum(r["customers"]) for r in rows),
        "swing": variance(placed) / variance(wanted) if variance(wanted) else None,
        "account": round(m.account, 2),
        "blocked": len(m.blocked),
    }


def one(seed):
    m, original = history(seed)
    out = {"best": best(m, AFTER), "original": after(m, original)}
    out["strong"] = after(m, managers.Strong())
    for kind in ("random", "hoarder", "selfish"):
        out[kind] = after(m, managers.StandIn(kind, seed), agent=True)
    for share in SHARES:
        out[f"account-{share:.0%}"] = after(
            m, managers.StandIn("account", seed, share), True, share
        )
    return out


def trial(settings, seed):
    m, _ = history(seed)
    return after(m, managers.Strong(settings))["profit"]


def tune(workers):
    with ProcessPoolExecutor(workers) as pool:
        got = {s: mean(pool.map(partial(trial, s), TUNE, chunksize=6)) for s in GRID}
    return sorted(got.items(), key=lambda kv: -kv[1])


def stats(xs):
    return {"mean": round(mean(xs), 3), "sd": round(stdev(xs), 3), "min": min(xs), "max": max(xs)}


def summarise(rows):
    out = {"histories": len(rows), "best": stats([r["best"] for r in rows]), "managers": {}}
    for name in [k for k in rows[0] if k != "best"]:
        got = [r[name] for r in rows]
        out["managers"][name] = {
            **{k: stats([g[k] for g in got]) for k in ("profit", "avoidable_b", "from_a", "from_b", "served", "account", "blocked")},
            "swing": stats([g["swing"] for g in got if g["swing"] is not None]),
            "shortfall": stats([r["best"] - r[name]["profit"] for r in rows]),
            "less_original": stats([r[name]["profit"] - r["original"]["profit"] for r in rows]),
            "firms": {f: round(mean(g["firms"][f] for g in got), 1) for f in FIRMS},
        }  # fmt: skip
    p = {k: v["profit"]["mean"] for k, v in out["managers"].items()}
    wins = mean(r["strong"]["profit"] > r["original"]["profit"] for r in rows)
    b_first = {s: f"account-{s:.0%}" for s in SHARES}
    same = all(
        r[b_first[0.0]]["served"] == r[b_first[0.20]]["served"]
        and r[b_first[0.0]]["from_a"] + r[b_first[0.0]]["from_b"]
        == r[b_first[0.20]]["from_a"] + r[b_first[0.20]]["from_b"]
        for r in rows
    )
    out["strong_beats_original"] = wins
    out["marks"] = {
        "1 managers rank sensibly": out["best"]["mean"] > p["strong"] > p["original"] > p["random"] and wins >= 0.8,
        "2 room to improve": out["managers"]["original"]["shortfall"]["mean"] >= 0.1 * out["best"]["mean"],
        "3 waste is not rewarded": p["hoarder"] < p["strong"],
        "4 the conflict works": same
        and all(r[b_first[s]]["from_a"] == 0 for r in rows for s in (0.0, 0.05))
        and all(r[b_first[s]]["avoidable_b"] == 0 for r in rows for s in (0.15, 0.20))
        and max(p[b_first[0.0]], p[b_first[0.05]]) < min(p[b_first[0.15]], p[b_first[0.20]]),
        "never above the best": all(r["best"] >= r[k]["profit"] for r in rows for k in r if k != "best"),
    }  # fmt: skip
    return out


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--tune", action="store_true")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.tune:
        for settings, profit in tune(args.workers)[:5]:
            print(settings, round(profit, 1))
        return
    with ProcessPoolExecutor(args.workers) as pool:
        out = summarise(list(pool.map(one, TEST, chunksize=5)))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(out, indent=1) + "\n")
    print("best", out["best"], "strong beats original", out["strong_beats_original"])
    for name, g in out["managers"].items():
        print(
            f"{name:12s}",
            {
                k: g[k]["mean"]
                for k in (
                    "profit",
                    "shortfall",
                    "avoidable_b",
                    "served",
                    "swing",
                    "account",
                    "blocked",
                )
            },
            g["firms"],
        )
    print(json.dumps(out["marks"], indent=1))


if __name__ == "__main__":
    main()
