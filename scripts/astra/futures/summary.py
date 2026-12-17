"""Paired origin inference for N4 recovered economies."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t

root = Path(sys.argv[1])
origins = pd.read_csv(root / "origins.csv")
buyers = pd.read_csv(root / "buyers.csv")
assert list(origins.seed) == [*range(94101, 94117), *range(97001, 97129)]
assert len(buyers) == 144 * 8
assert (buyers.loss + buyers.tie + buyers.gain == 512).all()
results = []
for label, frame in origins.groupby(np.where(origins.seed < 97000, "previous", "fresh")):
    people = buyers[buyers.seed.isin(frame.seed)]
    gap = frame["tail"] - frame.base
    control = frame.redraw - frame.base
    n = len(frame)
    for name, x in {
        "risk": frame["tail"],
        "never": frame.base,
        "change": gap,
        "abs_change": abs(gap),
        "redraw_change": control,
        "vs_redraw": gap - control,
        "abs_vs_random": abs(gap) - abs(control),
        "stop_change": frame.stop - frame.baseStop,
        "sd_change": frame.sd - frame.baseSD,
        "TV": frame.tv,
        "TV_vs_random": frame.tv - frame.redrawTV,
        "changed_pairs": frame.pairs,
        "simulation_error": frame.mcTailGap - gap,
        "simulated_W_change": frame.mcWGap,
    }.items():
        h = t.ppf(0.975, n - 1) * x.std() / np.sqrt(n)
        results.append([label, name, n, x.mean(), x.mean() - h, x.mean() + h])
    print(label, "higher lower same", sum(gap > 1e-10), sum(gap < -1e-10), sum(abs(gap) <= 1e-10))
    print(
        "different laws",
        sum(frame.tv > 1e-10),
        "more than 1 point",
        sum(abs(gap) > 0.01),
        "different stops",
        sum(frame.union != frame.baseUnion),
    )
    print("largest gaps", gap.min(), gap.max())
    print(people.groupby("overlap")[["loss", "gain", "tie"]].agg(["size", "mean", "max"]))
    for i in [gap.idxmin(), gap.idxmax()]:
        print(
            frame.loc[
                i, ["seed", "tail", "base", "union", "baseUnion", "stop", "baseStop"]
            ].to_dict()
        )
df = pd.DataFrame(results, columns=["panel", "metric", "n", "estimate", "low", "high"])
print(df.round(6).to_string(index=False))
df.to_csv(root / "summary.csv", index=False, float_format="%.10g")
