"""One independent row per initial history. Summary CSVs never pool dates."""

import csv
import json
import sys
from pathlib import Path
from statistics import mean, stdev

from scipy.stats import t

root, out = map(Path, sys.argv[1:])


def write(name, rows):
    with (out / (name + ".csv")).open("w") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)


def ci(x, k=1):
    m = mean(x)
    w = t.ppf(1 - 0.025 / k, len(x) - 1) * stdev(x) / len(x) ** 0.5
    return [round(float(z), 7) for z in [m, m - w, m + w]]


def panel(name, n):
    data = []
    for i in range(n):
        job = json.loads((root / name / f"{i:05}.json").read_text())
        assert job["origin"]["seed"] == 107001 + i
        row = job["result"]
        for r in row.values():
            assert abs(mean(r["outcome"]) - r["m"]["welfare"]) < 1e-6
        data.append(row)
    keys = list(data[0]["none"]["m"])
    table = [
        [
            "arm",
            "histories",
            *keys,
            "net",
            "lo95",
            "hi95",
            "hurt",
            "helped",
            "gainedMajorityHurt",
            "earlyPoorLatePoor",
        ]
    ]
    for arm in data[0]:
        base = (
            "thinNone"
            if arm.startswith("thin")
            else "lowNone"
            if arm.startswith("low")
            else "fixedNone"
            if arm == "fixed"
            else "none"
        )
        effects = [r[arm]["m"]["welfare"] - r[base]["m"]["welfare"] for r in data]
        diff = [
            [p - q for p, q in zip(r[arm]["outcome"], r[base]["outcome"], strict=True)]
            for r in data
        ]
        d = [x for group in diff for x in group]
        affected = [p for r in data for p in r[arm]["peopleData"] if p["poor"] > 0]
        table.append(
            [
                arm,
                n,
                *[round(mean(r[arm]["m"][j] for r in data), 7) for j in keys],
                *ci(effects),
                mean(v < -1e-8 for v in d),
                mean(v > 1e-8 for v in d),
                sum(mean(v) > 1e-8 and sum(x < -1e-8 for x in v) > 4 for v in diff),
                len(affected),
            ]
        )
    table[0][-1] = "peopleEverLowCash"
    write(name, table)
    return data


held = panel("held", 192)
long = panel("long", 32)


def v(r, key, m="welfare"):
    return r[key]["m"][m]


pairs = [
    ("B-A", "majority", "majority", "B", "A"),
    ("voluntary-equal", "voluntary", "equal", "welfare", "welfare"),
    ("mutual-screened", "mutual", "screened", "welfare", "welfare"),
]
z = [
    [
        "seed",
        *[p[0] for p in pairs],
        "screenGain",
        "voteFirst",
        "volEver",
        "volScreen",
        "volEqual",
        "shareC",
        "lastShare",
    ]
]
for i, r in enumerate(held):
    z.append(
        [
            107001 + i,
            *[v(r, a, k) - v(r, b, l) for _, a, b, k, l in pairs],
            v(r, "screened") - v(r, "none"),
            v(r, "majority", "first"),
            v(r, "voluntary", "ever"),
            v(r, "voluntary") - v(r, "screened"),
            v(r, "voluntary") - v(r, "equal"),
            v(r, "majority", "C"),
            v(r, "majority", "endSupport"),
        ]
    )
write("paired", z)
primary = [["contrast", "estimate", "lowerAdjusted", "upperAdjusted"]]
for j in range(1, 4):
    primary.append([z[0][j], *ci([row[j] for row in z[1:]], 3)])
write("primary", primary)
print(primary)
benefit = [r for r in z[1:] if r[4] > 1e-8]
print(
    "benefit, no majority, never voluntary, vol>screen,vol>equal",
    len(benefit),
    sum(not r[5] for r in benefit),
    sum(not r[6] for r in benefit),
    sum(r[7] > 1e-8 for r in z[1:]),
    sum(r[8] > 1e-8 for r in z[1:]),
)
rows = [["arm", "comparison", "outcome", "estimate", "low95", "high95"]]
for a, b in [
    ("voluntary", "screened"),
    ("mutual", "voluntary"),
    ("private", "exclusive"),
    ("freeVol", "freeScreen"),
    ("thin", "thinRebate"),
    ("thin", "thinCredit"),
    ("thin", "thinFixed"),
    ("thin", "thinUnlock"),
    ("low", "lowCredit"),
    ("adaptive", "majority"),
    ("blind", "cautious"),
    ("voluntary", "noExit"),
    ("cheap", "cheapEqual"),
]:
    for k in ["welfare", "active", "worst", "default", "poor", "persistent", "blocked"]:
        rows.append([a, b, k, *ci([v(r, a, k) - v(r, b, k) for r in held])])
write("contrasts", rows)
groups = [
    [
        "arm",
        "risk",
        "people",
        "meanRisk",
        "paid",
        "meanNet",
        "meanPoor",
        "liquid",
        "skill",
        "firstQuarterNet",
        "lastQuarterNet",
        "supportB",
        "supportC",
        "finalSupport",
    ]
]
for arm in [
    "equal",
    "screened",
    "voluntary",
    "private",
    "mutual",
    "majority",
    "thin",
    "thinRebate",
    "thinCredit",
    "lowMutual",
]:
    base = "thinNone" if arm.startswith("thin") else "lowNone" if arm.startswith("low") else "none"
    for high in [False, True]:
        people = [
            (x, y)
            for r in held
            for x, y in zip(r[arm]["peopleData"], r[base]["peopleData"], strict=True)
            if bool(x["risk"]) == high
        ]
        groups.append(
            [
                arm,
                "exposed" if high else "safe",
                len(people),
                *[
                    round(
                        mean(
                            x[k] - (y[k] if k in ("welfare", "early", "late") else 0)
                            for x, y in people
                        ),
                        6,
                    )
                    for k in (
                        "risk",
                        "paid",
                        "welfare",
                        "poor",
                        "liquid",
                        "skill",
                        "early",
                        "late",
                        "B",
                        "C",
                        "final",
                    )
                ],
            ]
        )
write("incidence", groups)
