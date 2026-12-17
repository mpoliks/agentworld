"""Representative timings, excluding imports. Never write into prior runs."""

import json
import sys
import tempfile
import time
from pathlib import Path

from scripts.astra import scale
from scripts.astra.cycle2 import exposure, necessity, sweep
from scripts.astra.passive import batch
from scripts.astra.replay import _evaluate, _RunSpec

times = {}


def measure(label, fn, *args):
    start = time.monotonic()
    fn(*args)
    times[label] = time.monotonic() - start


with tempfile.TemporaryDirectory() as work:
    measure("scale-small-0", scale.run, (Path(work), "small", 0, True))
    measure("candidate-0", _evaluate, exposure.POINT, _RunSpec(), 0)
    measure("cycle2-one-path", exposure.path, exposure.config("candidate", 72001, 1, 1))
    measure("cycle2-necessity-four", necessity.probe, 73001, 0, "per_component")
    if Path(sys.argv[1]).is_dir():
        measure("cycle2-sweep", sweep.summary, Path(sys.argv[1]), "holdout")
    measure(
        "cycle3-240",
        lambda: sum(
            len(r["frames"]) for r in batch.records(76001, ("base", "stable", "cheap", "highfee"))
        ),
    )
print(json.dumps(times, indent=2))
