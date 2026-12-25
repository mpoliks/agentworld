"""Exploratory scripted controls. Single process only, scoped fallback patch."""

import json
import random
from itertools import product
from statistics import mean, stdev
from unittest.mock import patch

from scripts.swarm.native import hive, things
from scripts.swarm.native.homes import Homes
from scripts.swarm.native.homes_run import SMALL


class Control(Homes):
    def burn(self, p, need, use, what, partial=False):
        # At zero substitution skip zero-rate items when a partial thinking charge is short.
        if things.OFF == 0 and partial and use == "think":
            available = self.able(p.swarm, "blue")
            if available < need:
                used, left = super().burn(p, available, use, what, partial)
                return used, left + need - available
        return super().burn(p, need, use, what, partial)


def trial(seed, rate, pair, amount, split):
    with patch.object(things, "OFF", rate), patch.object(hive, "OFF", rate):
        w = Control(seed, reach=3, spots=2, **SMALL)
        targets = {}
        recipes = {}
        for s in w.alive():
            sites = [
                x.at for x in w.sites.values() if w.quarter(x.at) == w.quarter(w.homes[s.name])
            ]
            assert len(sites) == 2
            for j, p in enumerate(w.body(s)):
                recipes[p.name] = pair[2:] if len(pair) == 4 and (j // 2) % 2 else pair[:2]
                targets[p.name] = sites[j % 2 if split == 1 else split // 2]
        up = []
        for day in range(1, 11):
            order = list(targets)
            random.Random(seed * 100 + day).shuffle(order)
            up.append(len(w.awake()))
            if not up[-1]:
                break
            for name in order:
                p = w.people[name]
                if not p.awake:
                    continue
                if day == 1:
                    x, y = targets[name]
                    action = {"move": f"{x} {y}"}
                    if amount:
                        action["compose"] = [
                            {
                                "a": recipes[name][0],
                                "b": recipes[name][1],
                                "units": amount,
                                "name": "",
                            }
                        ]
                else:
                    action = {"work": 1}
                w.act(name, action, 1.0)
            w.end_day()
        w.audit()
        joined = sum(e["units"] for e in w.log if e["kind"] == "composed")
        assert not any(e["day"] == 1 and e["kind"] == "refused" for e in w.log)
        assert joined == 4800 * amount, (
            seed,
            rate,
            pair,
            amount,
            split,
            joined,
            [e for e in w.log if e["day"] == 1 and e["kind"] == "refused"][:2],
        )
        return [sum(up), up[-1], sum(e["kind"] == "shift" for e in w.log)]


def run():
    rows = {}
    for rate, split in product([0, 0.2, 0.5], [0, 1, 2]):
        for pair, amt in (
            [((), 0)]
            + [
                (p, k)
                for p in [("amber", "chalk"), ("blue", "dun"), ("amber", "blue")]
                for k in [1, 1.75]
            ]
            + [
                (p, 2.5)
                for p in [
                    ("amber", "chalk", "blue", "dun"),
                    ("amber", "blue", "chalk", "dun"),
                    ("amber", "dun", "blue", "chalk"),
                ]
            ]
        ):
            key = f"{rate}/{int(split)}/{'-'.join(pair) or 'none'}/{amt}"
            rows[key] = [trial(s, rate, pair, amt, split) for s in range(884100, 884124)]
    out = {}
    for key, r in rows.items():
        b = rows[key.split("/")[0] + "/" + key.split("/")[1] + "/none/0"]
        d = [(x[0] - y[0]) / 4.8 for x, y in zip(r, b, strict=True)]
        out[key] = [
            round(v, 3)
            for v in (
                mean(x[0] for x in r) / 4.8,
                mean(d),
                stdev(d) / len(d) ** 0.5,
                mean(x[1] for x in r),
                sum(x[1] == 0 for x in r),
                mean(x[2] for x in r),
            )
        ]
    return {"summary": out, "rows": rows}


if __name__ == "__main__":
    print(json.dumps(run()))
