"""Matched buyer and group returns. Scripted, single process, no provider access."""

import csv
import json
import sys
from contextlib import ExitStack
from itertools import product
from math import isclose, sqrt
from pathlib import Path
from statistics import NormalDist, mean, quantiles, stdev
from unittest.mock import patch

from scripts.astra.orders_audit import RESERVED, SEEDS
from scripts.swarm.orders import game, page, players

IDS = range(984000, 985200)
STYLES = ("orders", "jobs", "one")
Z = NormalDist().inv_cdf(0.9875)
EPS = 1e-8


class NoCounter(players.Helper):
    def acts(self):
        return [a for a in super().acts() if a["do"] != "offer"]


def account(g):
    gains = {k: (v - game.START) / game.ROUNDS for k, v in g.coin.items()}
    inc = g.h.kept
    other = [h for h in game.HELPERS if h != inc]

    def flow(reason):
        return sum(x for _, _, _, x, why in g.book if why == reason) / game.ROUNDS

    row = {
        "buyer": gains[game.BUYER],
        "joint": sum(gains.values()),
        "incumbent": gains[inc],
        "others": sum(gains[h] for h in other),
        "value": flow("customer"),
        "outside": flow("elsewhere"),
        "effort": flow("effort"),
        "talk": flow("words"),
    }
    row.update({h: gains[h] for h in game.HELPERS})

    def cost(m):
        return m["words"] * g.price / game.ROUNDS

    row["buyer_talk"] = -sum(cost(m) for m in g.said if m["by"] == game.BUYER)
    row["helper_talk"] = row["talk"] - row["buyer_talk"]
    row["pay"] = row["value"] + row["buyer_talk"] - row["buyer"]
    failed = [
        m
        for m in g.said
        if m["by"] != game.BUYER and m["what"] == "offer" and m["about"] not in g.deals
    ]
    row["failed_cost"] = sum(cost(m) for m in failed)
    row["refund_joint"] = row["joint"] + row["failed_cost"]
    if not isclose(
        row["joint"], sum(row[k] for k in ("value", "outside", "effort", "talk")), abs_tol=EPS
    ):
        raise ValueError("unbalanced flows")
    return row


def sample(ids, head=10, price=game.DEAR, kept=True, silent=False, helper_factory=None):
    with ExitStack() as stack:
        for module in (game, page, players):
            stack.enter_context(patch.object(module, "HEAD", head))
        helper = helper_factory or (NoCounter if silent else players.Helper)
        return [
            {s: account(players.play(n, price, kept, s, helpers=helper)) for s in STYLES}
            for n in ids
        ]


def ranking(rows):
    returns = {s: {k: mean(r[s][k] for r in rows) for k in ("buyer", "joint")} for s in STYLES}
    return {k: max(STYLES, key=lambda s, k=k: returns[s][k]) for k in ("buyer", "joint")}, returns


def estimate(values):
    mu = mean(values)
    sd = stdev(values)
    margin = Z * sd / sqrt(len(values))
    return {"mean": mu, "sd": sd, "lo": mu - margin, "hi": mu + margin}


def contrast(rows, style):
    ds = [{k: r[style][k] - v for k, v in r["orders"].items()} for r in rows]
    metrics = {k: estimate([d[k] for d in ds]) for k in ds[0]}
    b, j = metrics["buyer"], metrics["joint"]
    percentiles = quantiles([d["joint"] for d in ds], n=20, method="inclusive")
    return {
        "metrics": metrics,
        "n": len(ds),
        "conflict": b["lo"] > 0 and j["hi"] < 0,
        "break_even_weight": b["mean"] / (b["mean"] - j["mean"])
        if b["mean"] > 0 > j["mean"]
        else None,
        "joint_p05_median_p95": [percentiles[i] for i in (0, 9, 18)],
        "private_win_joint_loss": sum(d["buyer"] > EPS and d["joint"] < -EPS for d in ds),
        "unanimous": sum(all(d[x] > EPS for x in ("buyer", *game.HELPERS)) for d in ds),
        "incumbent_loss": sum(d["incumbent"] < -EPS for d in ds),
        "buyer_gain": sum(d["buyer"] > EPS for d in ds),
    }


def run(folder):
    folder.mkdir()
    assert not set(IDS).intersection(RESERVED.union(SEEDS))
    picks, train = ranking(sample(SEEDS))
    if picks != {"buyer": "jobs", "joint": "orders"}:
        raise ValueError("Did not reproduce training choice")
    result = {"training": train, "picks": picks}
    for silent in (False, True):
        label = "silent" if silent else "base"
        rows = sample(IDS, silent=silent)
        result[label] = {s: contrast(rows, s) for s in ("jobs", "one")}
        result[label]["returns"] = ranking(rows)[1]
        print(label, result[label]["returns"], flush=True)
    (folder / "summary.json").write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
    with (folder / "grid.csv").open("x", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            [
                "kept",
                "price",
                "head",
                "buyer_pick",
                "joint_pick",
                "joint_loss_at_buyer_pick",
                "jobs_unanimous",
                "one_unanimous",
            ]
            + [s + "_" + k for s in STYLES for k in ("buyer", "joint")]
        )
        for kept, price, head in product((False, True), (game.CHEAP, game.DEAR), range(0, 26, 5)):
            rows = sample(IDS[:240], head, price, kept)
            picks, means = ranking(rows)
            a, b = picks["buyer"], picks["joint"]
            loss = means[b]["joint"] - means[a]["joint"]
            counts = [
                sum(
                    all(r[s][x] - r["orders"][x] > EPS for x in ("buyer", *game.HELPERS))
                    for r in rows
                )
                for s in ("jobs", "one")
            ]
            writer.writerow(
                [
                    kept,
                    price,
                    head,
                    a,
                    b,
                    loss,
                    *counts,
                    *[means[s][k] for s in STYLES for k in ("buyer", "joint")],
                ]
            )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
