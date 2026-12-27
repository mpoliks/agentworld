"""Post hoc paired memory contrast and early-to-late transitions."""

import sys
from collections import Counter
from pathlib import Path

from scripts.astra.bid_summary import estimate, write
from scripts.astra.exposure_summary import aggregate


def run(folder, out):
    samples = aggregate(folder)

    def contrast(window, a, b):
        x, y = (samples[window, 10, k]["targeted"] for k in (a, b))
        return [v - w for v, w in zip(x, y, strict=True)]

    windows = ("21-40", "41-100", "101-120")
    write(
        out / "memory.csv",
        [{"window": w, **estimate(contrast(w, "helpers", "buyer"))} for w in windows],
    )

    def sign(x):
        return "higher" if x > 0 else "lower" if x < 0 else "equal"

    counts = Counter(
        tuple(map(sign, values))
        for values in zip(*(contrast(w, "target", "free") for w in windows), strict=True)
    )
    write(
        out / "transitions.csv",
        [
            dict(zip(windows, key, strict=True)) | {"histories": n}
            for key, n in sorted(counts.items())
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
