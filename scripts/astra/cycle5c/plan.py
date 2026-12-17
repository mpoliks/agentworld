"""Allocate independent economic histories before opening outcomes."""

import json
from pathlib import Path

from scipy.stats import nct, t

menu = []
for suffix, extra in [
    ("", {}),
    ("low", {"loss": 0.001}),
    ("high", {"loss": 0.02}),
    ("never", {"origin": "never"}),
]:
    for a in ("fixed", "rotate"):
        menu.append({"name": a + suffix, "strategy": a, **extra})
for name, ids in [("bench", [100701, 100702]), ("fresh", range(101001, 101321))]:
    Path(__file__).with_name(name + ".json").write_text(
        "[\n"
        + ",\n".join(json.dumps({"seed": i, "menu": menu}, separators=(",", ":")) for i in ids)
        + "\n]\n"
    )
for n in [128, 320]:
    for sd in [0.152427, 0.104628]:
        q = t.ppf(1 - 0.05 / 6, n - 1)
        shift = n**0.5 * 0.03 / sd
        print(n, sd, nct.sf(q, n - 1, shift) + nct.cdf(-q, n - 1, shift))
