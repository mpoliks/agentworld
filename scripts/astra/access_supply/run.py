"""Surface renewal only. One process per map, at most two at once."""

import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

from scripts.astra.access_time import run as base
from scripts.astra.access_time.analyse import rows


def season(t):
    return 1 + 0.45 * math.sin(2 * math.pi * t / 30)


T = range(1, 481)
LEVEL = sum(0.991**t * season(t) for t in T) / sum(map(season, T))
SCHEDULES = {"D": None, "S": 1, "H": 2, "L": LEVEL}


def world(key):
    scale = SCHEDULES[key]

    class Renewal(base.Sandbox):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            if scale is not None:
                self.dearer = 0
                for site in self.sites.values():
                    if site["what"] == base.E:
                        site["flow"] *= scale

    return Renewal


@patch("scripts.swarm.native.sandbox.ThreadPoolExecutor", base.serial)
def checkpoint(job):
    folder, seed = job
    dest = folder / f"{seed}.json"
    if dest.exists():
        return seed
    output = {}
    for key in SCHEDULES:
        data = {}
        for arm in base.ARMS:
            with patch.object(base, "Sandbox", world(key)):
                raw = base.simulate(seed, arm)
            if seed == 920000 and key == "D":
                assert raw == base.simulate(seed, arm)
            data[arm] = {
                str(h): base.metrics(row) | {"living": sum(p[1] for p in row["people"])}
                for h, row in raw.items()
            }
        output[key] = list(rows(data))
    tmp = dest.with_suffix(".tmp")
    tmp.write_text(json.dumps(output))
    tmp.replace(dest)
    return seed


if __name__ == "__main__":
    folder = Path(sys.argv[2])
    folder.mkdir(exist_ok=True)
    seeds = {"dev": [920000], "held": range(920100, 920132)}[sys.argv[1]]
    with ProcessPoolExecutor(2) as pool:
        for seed in pool.map(checkpoint, [(folder, s) for s in seeds]):
            print(seed, flush=True)
