"""Generate held-out plan and show sensitivity against zero."""

import json
from pathlib import Path

from scipy.stats import nct, t

n = 192
for name, jobs in [
    ("held", [{"seed": 107001 + i, "turns": 10000, "capture": i == 0} for i in range(n)]),
    ("long", [{"seed": 107001 + i, "turns": 100000, "small": True} for i in range(32)]),
]:
    Path(__file__).with_name(name + ".json").write_text(json.dumps(jobs, indent=1) + "\n")
for sd, effect in [(0.24, 0.06), (17.19, 4.5), (11.25, 3)]:
    q = t.ppf(1 - 0.05 / 6, n - 1)
    shift = n**0.5 * effect / sd
    print(effect, nct.sf(q, n - 1, shift) + nct.cdf(-q, n - 1, shift))
