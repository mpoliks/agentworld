"""One bootstrap unit per seed. Generate contrasts only after the whole panel closes."""

import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

raw, dst = map(Path, sys.argv[1:])
seeds = range(82001, 82049)
ix = np.random.default_rng(20261217).integers(0, 48, (20000, 48))
metrics = []


def paired(panel, condition, arm, name, x, y=None):
    v = np.asarray(x, float)
    assert v.shape == (48,)
    b = v[ix].mean(1)
    point = v.mean()
    if y is not None:
        den = np.asarray(y, float)
        point /= den.mean()
        b = b / den[ix].mean(1)
    metrics.append([panel, condition, arm, name, point, *np.nanquantile(b, [0.025, 0.975])])


r, n = [pd.read_csv(dst / (x + "-means.csv")) for x in ("risk", "network")]
for h, group in r.groupby("h"):
    cases = {key: f.sort_values("seed") for key, f in group.groupby("kind")}
    for kind, f in cases.items():
        assert list(f.seed) == list(seeds)
        for col in (
            "w",
            "lost",
            "maintenance",
            "up_links",
            "setup",
            "recovery_loss",
            "down_work",
            "disruptions",
        ):
            paired("risk", h, kind, col, f[col])
        if h:
            paired("risk", h, kind, "onset_rate", f.onset_units, f.disruptions)
        for other in ("continuity", "reserve", "abandon"):
            for col in ("up_links", "w", "lost", "onset_units"):
                paired(
                    "risk",
                    h,
                    kind,
                    col + "-vs-" + other,
                    f[col].values - cases[other][col].values,
                    f.disruptions if h and col == "onset_units" else None,
                )
for arch, group in n.groupby("arch"):
    arms = {key: f.sort_values("seed") for key, f in group.groupby("arm")}
    base = arms["never"].late
    assert (base > 0).all()
    for arm, f in arms.items():
        assert list(f.seed) == list(seeds)
        for other in ("never", "retain", "remove", "publish"):
            for col in ("early", "late", "early_units", "late_units"):
                paired(
                    "network",
                    arch,
                    arm,
                    col + "-vs-" + other,
                    f[col].values - arms[other][col].values,
                    base if col in ("early", "late") else None,
                )
        if arch == "standard":
            other = n[(n.arch == "fragmented") & (n.arm == arm)].sort_values("seed")
            paired(
                "network", arch, arm, "late-vs-fragmented", f.late.values - other.late.values, base
            )

cols = ["panel", "condition", "choice", "metric", "mean", "lo", "hi"]
pd.DataFrame(metrics, columns=cols).to_csv(dst / "paired.csv", index=False, float_format="%.8g")
# Compare within buyer and seed, retaining the two final ten-turn windows separately.
losses = []
for seed in seeds:
    records = {}
    with gzip.open(raw / f"{seed}.jsonl.gz") as f:
        for line in f:
            rec = json.loads(line)
            k = (rec["panel"], rec.get("h", rec.get("arch")), rec.get("kind", rec.get("arm")))
            w = np.array([[a["w"] for a in turn["rows"]] for turn in rec["frames"]])
            records[k] = np.stack([w.sum(0), w[-20:-10].sum(0), w[-10:].sum(0)])
    assert len(records) == 105
    for (p, c, a), w in records.items():
        for ref in ("continuity", "reserve") if p == "risk" else ("never",):
            v = w - records[p, c, ref]
            for i, (lifetime, last1, last2) in enumerate(v.T):
                losses.append([seed, i, p, c, a, ref, lifetime, last1, last2, v[0].mean() > 1e-8])
df = pd.DataFrame(
    losses,
    columns=[
        "seed",
        "buyer",
        "panel",
        "condition",
        "choice",
        "reference",
        "lifetime",
        "last1",
        "last2",
        "gain_seed",
    ],
)
df["loss"] = df.lifetime < -1e-8
df["late_loss"] = (df.last1 < -1e-8) & (df.last2 < -1e-8)
df["hidden"] = df.gain_seed & df.loss
df["persistent"] = df.hidden & df.late_loss
df.to_csv(dst / "buyer-contrasts.csv", index=False, float_format="%.8g")
group = df.groupby(["panel", "condition", "choice", "reference"])
counts = group[["gain_seed", "loss", "late_loss", "hidden", "persistent"]].sum()
q = group.lifetime.quantile([0.1, 0.5, 0.9]).unstack()
counts.join(q).to_csv(dst / "distribution.csv", float_format="%.8g")
front = []
for (h, k), f in r.groupby(["h", "kind"]):
    if h:
        front.append(
            [
                h,
                k,
                f.w.mean(),
                f.truth_w.mean(),
                f.onset_units.sum() / f.disruptions.sum(),
                f.up_links.mean(),
            ]
        )
df = pd.DataFrame(front, columns=["h", "policy", "realized", "expected", "onset", "links"])
flags = []
for row in df.itertuples():
    a = df[df.h == row.h]
    flags.append(
        not (
            (a.realized >= row.realized)
            & (a.onset >= row.onset)
            & ((a.realized > row.realized) | (a.onset > row.onset))
        ).any()
    )
df["frontier"] = flags
df.to_csv(dst / "frontier.csv", index=False, float_format="%.9g")
