"""Recompute exact paired tests independently. Run operator scorer in scratch only."""

import json
import tarfile
import tempfile
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import mean
from unittest.mock import patch

from scripts.swarm.native import homes_run as h


def audit():
    rows = {}
    details = {}
    with (
        tempfile.TemporaryDirectory() as tmp,
        tarfile.open("outputs/records/native-homes-games.tar.xz") as t,
    ):
        root = Path(tmp)
        for m in t:
            g = json.load(t.extractfile(m))
            if g["seed"] not in range(321, 327):
                continue
            name, leaf = m.name.split("/")
            assert (
                leaf == "game.json" and name.startswith("homes-") and name.endswith(str(g["seed"]))
            )
            (root / name).mkdir()
            (root / name / leaf).write_text(json.dumps(g))
            events = g["log"]
            days = [e for e in events if e["kind"] == "day"]
            assert [e["day"] for e in days] == list(range(1, len(days) + 1)) and len(days) <= 10
            first = {p for p in days[0]["people"] if int(p.rsplit("-", 1)[1]) <= 12}
            assert len(first) == 48
            up = sum(d["people"][p][2] for d in days for p in first.intersection(d["people"]))
            trades = sum(e["kind"] == "trade" for e in events)
            joined = (
                sum(e["units"] for e in events if e["day"] == 1 and e["kind"] == "composed") / 100
            )
            inputs = Counter()
            for e in events:
                if e["day"] == 1 and e["kind"] == "composed":
                    for part in e["parts"]:
                        inputs[part] += e["units"]
            sites = {tuple(v[0]) for v in g["sites"].values()}
            positions = Counter(
                tuple(v[0])
                for p, v in days[0]["people"].items()
                if p in first and tuple(v[0]) in sites
            )
            details[name] = {k: inputs[k] / 100 for k in ("amber", "blue", "chalk", "dun")}
            details[name].update(
                on_site=sum(positions.values()),
                sites_used=len(positions),
                excess=sum(max(0, n - 8) for n in positions.values()),
                shifts_day2=sum(e["day"] == 2 and e["kind"] == "shift" for e in events),
            )
            rows[name] = [up, trades, joined, len(days)]
        assert len(rows) == 24
        with (
            patch.object(h.hr, "OUT", root),
            patch.object(h, "write_json"),
            patch.object(h.hr, "over", lambda name, days: name in rows),
        ):
            for fn, key in [(h.score_turns, "turns"), (h.score_offers, "offers")]:
                got = fn()
                assert json.loads(json.dumps(got)) == json.loads(
                    Path(f"outputs/native/{key}.json").read_text()
                ), list(got)
    result = {}
    for i, k in enumerate(["awake", "swaps", "joined_per_side_day1"]):

        def arm(names, i=i):
            return [
                mean(rows[f"homes-{n}-2-s{s}"][i] for n in names) / (480 if i == 0 else 1)
                for s in range(321, 327)
            ]

        a, b = arm(["near", "kept"]), arm(["turns", "both"])
        d = [y - x for x, y in zip(a, b, strict=True)]
        p = (
            sum(
                abs(sum(v * s for v, s in zip(d, signs, strict=True))) >= abs(sum(d)) - 1e-10
                for signs in product([-1, 1], repeat=6)
            )
            / 64
        )
        result[k] = {
            "simultaneous": mean(a),
            "turns": mean(b),
            "differences": d,
            "p": p,
            "without321": mean(d[1:]),
        }
    descriptive = {}
    for k in next(iter(details.values())):
        descriptive[k] = [
            mean(d[k] for name, d in details.items() if name.split("-")[1] in arms)
            for arms in [("near", "kept"), ("turns", "both")]
        ]
    return {"tests": result, "rows": rows, "day1_and_next_shifts": descriptive}


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
