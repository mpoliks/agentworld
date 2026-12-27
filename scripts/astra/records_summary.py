"""Verify paid handovers, summarize private costs and paired net returns."""

import csv
import itertools
import sys
from collections import Counter, defaultdict
from math import fsum, isclose
from pathlib import Path
from statistics import mean

from scripts.astra.bid_summary import estimate, write
from scripts.astra.commercial_records import ROLES, RULES, T, changes, game
from scripts.astra.hiring_retry import N

WINDOWS = ((1, 200), (101, 140), (141, 200), (181, 200))
PAIRS = (
    ("withdraw", "voluntary"),
    ("withdraw", "never"),
    ("voluntary", "never"),
    ("mandatory", "never"),
    ("triple", "never"),
    ("placebo", "never"),
    ("voluntary_target", "voluntary"),
    ("never_target", "never"),
)
METRICS = (
    "net",
    "buyer_net",
    "helpers_net",
    *game.HELPERS,
    "joint",
    "cost",
    "targeted",
    "formed",
    "value",
)


def verify(rows):
    if any(len(v) != T for v in rows.values()):
        raise ValueError("incomplete")
    for h in (10, 25):
        if rows[h, "withdraw"][:100] != rows[h, "voluntary"][:100]:
            raise ValueError("anticipation")
        for a, b in zip(rows[h, "placebo"], rows[h, "never"], strict=True):
            if a["gross"] != b["gross"]:
                raise ValueError("placebo action mismatch")


def read(folder, i):
    data = {(h, a): [] for h in (10, 25) for a in RULES}
    schedule = changes(i)
    with (folder / f"{i:02}.csv").open() as stream:
        for record in csv.DictReader(stream):
            arm = record.pop("arm")
            rows = data[int(record.pop("head")), arm]
            t = int(record.pop("t"))
            role = record.pop("entrant")
            if int(record.pop("history")) != i or t != len(rows) + 1 or role != schedule.get(t, ""):
                raise ValueError("schedule mismatch")
            r = {k: float(v) for k, v in record.items()}
            n, f, d = r["available"], r["fee"], r["delivered"]
            if (
                not 0 <= d <= n <= 30
                or (d and not f)
                or (n and not role)
                or (arm == "placebo" and d)
            ):
                raise ValueError("file mismatch")
            if f and (
                not n
                or arm.startswith("never")
                or (arm == "withdraw" and t >= 101)
                or not isclose(f, (0.30 + 0.03 * n) * (3 if arm == "triple" else 1))
            ):
                raise ValueError("fee mismatch")
            if (
                r["targeted"] + r["orders"] + r["broadcast"] != 1
                or not 0 <= r["accepted"] <= r["attempts"] <= r["eligible"]
            ):
                raise ValueError("choice mismatch")
            r["gross"] = tuple(v for k, v in r.items() if k not in ("fee", "delivered"))
            r["entrant"] = role
            r["cost"] = f / game.ROUNDS
            r["net"] = r["joint"] - r["cost"]
            r["buyer_net"] = r["buyer"] - (role == game.BUYER) * r["cost"]
            if role in game.HELPERS:
                r[role] -= r["cost"]
            r["helpers_net"] = sum(r[h] for h in game.HELPERS)
            if not isclose(r["net"], r["buyer_net"] + r["helpers_net"], abs_tol=1e-8):
                raise ValueError("unbalanced books")
            rows.append(r)
    verify(data)
    return data


def adoption(records):
    paid = [r["fee"] > 0 for r in records]
    return Counter(
        entries=len(paid),
        eligible=sum(r["available"] > 0 for r in records),
        paid=sum(paid),
        received=sum(r["delivered"] > 0 for r in records),
        sent_rows=sum(r["available"] for r in records if r["fee"]),
        received_rows=sum(r["delivered"] for r in records),
        consecutive=sum(x and y for x, y in itertools.pairwise(paid)),
        lapsed=sum(x and not y for x, y in itertools.pairwise(paid)),
        declined_nonempty=sum(
            a and not b and r["available"] > 0
            for a, b, r in zip(paid[:-1], paid[1:], records[1:], strict=True)
        ),
        restarted=sum(
            not paid[j - 1] and paid[j] and any(paid[: j - 1]) for j in range(2, len(paid))
        ),
        chains=int(all(paid[:4])),
        roles=1,
    )


def run(folder, out):
    values = defaultdict(list)
    uptake = defaultdict(Counter)
    cohorts = defaultdict(Counter)
    for i in range(N):
        for (h, arm), rows in read(folder, i).items():
            for role in ROLES:
                records = [r for r in rows if r["entrant"] == role]
                side = "buyer" if role == game.BUYER else "helpers"
                uptake[h, arm, side].update(adoption(records))
                for g, r in enumerate(records, 1):
                    cohorts[h, arm, side, g].update(
                        entries=1,
                        nonempty=int(r["available"] > 0),
                        paid=int(r["fee"] > 0),
                        received=int(r["delivered"] > 0),
                        coin=r["fee"],
                    )
            for start, end in WINDOWS:
                sample = rows[start - 1 : end]
                for k in METRICS:
                    values[h, arm, f"{start}-{end}", k].append(
                        fsum(r[k] for r in sample) / len(sample)
                    )
    pairs = []
    for h in (10, 25):
        for start, end in WINDOWS:
            w = f"{start}-{end}"
            for a, b in PAIRS:
                for k in METRICS:
                    x, y = values[h, a, w, k], values[h, b, w, k]
                    pairs.append(
                        {
                            "head": h,
                            "window": w,
                            "arm": a,
                            "baseline": b,
                            "metric": k,
                            "a": mean(x),
                            "b": mean(y),
                        }
                        | estimate([u - v for u, v in zip(x, y, strict=True)])
                    )
            d, e, f, g = (
                values[h, a, w, "targeted"]
                for a in ("voluntary_target", "voluntary", "never_target", "never")
            )
            x = [u - v for u, v in zip(d, e, strict=True)]
            y = [u - v for u, v in zip(f, g, strict=True)]
            pairs.append(
                {
                    "head": h,
                    "window": w,
                    "arm": "exposure_paid",
                    "baseline": "exposure_never",
                    "metric": "targeted",
                    "a": mean(x),
                    "b": mean(y),
                }
                | estimate([u - v for u, v in zip(x, y, strict=True)])
            )
    out.mkdir()
    write(
        out / "cohorts.csv",
        [
            {"head": h, "arm": a, "side": s, "generation": g, **v}
            for (h, a, s, g), v in sorted(cohorts.items())
        ],
    )
    write(out / "contrasts.csv", pairs)
    write(
        out / "adoption.csv",
        [{"head": h, "arm": arm, "side": s, **v} for (h, arm, s), v in uptake.items()],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
