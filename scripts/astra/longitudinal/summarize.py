"""One row per seed and condition. Use Student intervals for exploratory precision."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import nct, t

raw, dst = map(Path, sys.argv[1:])
dst.mkdir(exist_ok=True)


def save(df, name):
    df.to_csv(dst / (name + ".csv"), index=False, float_format="%.10g")


def read(panel):
    plan = json.loads(Path(__file__).with_name(panel + ".json").read_text())
    rows = [json.loads((raw / panel / f"{i:05}.json").read_text()) for i in range(len(plan))]
    assert [r.pop("config") for r in rows] == plan
    return pd.DataFrame(rows)


bench = read("bench")
save(bench[["seed", "T", "n", "seconds", "MiB", "early", "last", "post", "rho", "ess"]], "bench")
x = read("panel")
assert not x.duplicated(["case", "seed"]).any()
buyers = []
for row in x.itertuples():
    for i, w in enumerate(row.totals):
        buyers.append([row.seed, row.case, i, w])
save(pd.DataFrame(buyers, columns=["seed", "case", "buyer", "gap"]), "buyers")
save(x.drop(columns=["totals", "windows"]), "panel")
save(
    pd.DataFrame(
        [[r.seed, r.case, *w] for r in x.itertuples() for w in r.windows],
        columns=["seed", "case", "end", "gap", "reference", "closing_links"],
    ),
    "windows",
)
z = {k: f.set_index("seed") for k, f in x.groupby("case")}
assert (z["stable"].post == z["delayed"].post).all()
assert (z["long"].early == z["short"].early).all()
assert (z["long"].switches == 0).all()
report = []


def estimate(case, measure, v):
    n = len(v)
    sd = np.std(v, ddof=1)
    se = sd / np.sqrt(n)
    half = t.ppf(0.975, n - 1) * se
    avg = np.mean(v)
    report.append([case, measure, n, avg, sd, se, avg - half, avg + half])


for k, f in z.items():
    for col in [
        "early",
        "post",
        "last",
        "links",
        "w",
        "output",
        "repeatCost",
        "finish",
        "preLinks",
        "lastBase",
    ]:
        estimate(k, col, f[col])
    estimate(k, "margin", f["last"] + 0.05 * f.lastBase)
for a, b in [
    ("stable", "delayed"),
    ("finite", "rolling"),
    ("scale512d6", "scale8d6"),
    ("scale512d3", "scale512d6"),
]:
    for col in ["early", "post", "last", "w", "output"]:
        estimate(a + " minus " + b, col, z[a][col] - z[b][col])
paths = pd.DataFrame(
    [json.loads((raw / "passive2" / f"{i}.json").read_text()) for i in range(94101, 94109)]
)
save(paths, "passive")
for col in ["early", "post", "last"]:
    estimate("N1", col, paths[col])
(dst / "exact.json").write_bytes((raw / "passive2/exact.json").read_bytes())
d = json.loads((raw / "diagnose.json").read_text())
assert len(d) == 16
for r in d:
    assert [p["total"] for p in r["people"]] == z["long"].loc[r["seed"], "totals"]
people = pd.DataFrame(
    [{"seed": r["seed"], "buyer": i, **p} for r in d for i, p in enumerate(r["people"])]
)
save(people, "overlap")
for key in d[0]["windows"]:
    for col in ["w", "links", "units"]:
        estimate(key, col, [r["windows"][key][col] for r in d])
save(
    pd.DataFrame(report, columns=["case", "metric", "n", "mean", "sd", "se", "lo", "hi"]),
    "intervals",
)


def power(n, effect, sd):
    q = t.ppf(0.975, n - 1)
    a = np.sqrt(n) * effect / sd
    return nct.sf(q, n - 1, a) + nct.cdf(-q, n - 1, a)


plans = []
for key, frame in [("long", z["long"]), ("short", z["short"]), ("N1", paths)]:
    for col in ["early", "last", "post"]:
        sd = frame[col].std()
        for frac in [0.05, 0.01]:
            effect = frac * (8.646179277866752 if key == "N1" else 8.53)
            if sd == 0:
                plans.append([key, col, frac, sd, None, None])
                continue
            n = next(n for n in range(2, 10000) if power(n, effect, sd) >= 0.8)
            plans.append([key, col, frac, sd, n, power(len(frame), effect, sd)])
save(
    pd.DataFrame(plans, columns=["case", "metric", "fraction", "sd", "required", "power"]), "power"
)
