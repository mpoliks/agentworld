"""Paired measures, one row per independent seed, policy, case and maintenance cost."""

import csv
import sys
from itertools import groupby
from pathlib import Path

import numpy as np

from scripts.astra.passive.batch import load
from scripts.astra.passive.market import ARMS, BUYERS, N

W, PROD, NOM, SHARE, LINKS, READY, REDUNDANT, SETUP, MAINT, EXCLUSIVE, DIVERSITY = range(11)
LABELS = [
    "welfare",
    "made",
    "nominal",
    "use",
    "links",
    "ready",
    "redundant",
    "setup",
    "maintenance",
    "exclusive",
    "diversity",
]
PHASES = {"a": (1, 20), "bc": (21, 80), "d": (81, 100), "early": (101, 120), "late": (141, 160)}


def measures(rec):
    c = rec["config"]
    rows = []
    for f in rec["frames"]:
        a = f["agents"]
        sellers = [x[1] for x in a if x[1] is not None]
        exclusive = sum(len(set(x[11]) - set(x[6])) for x in a) if f["operator"] is not None else 0
        rows.append(
            [
                sum(x[10] for x in a),
                len(sellers),
                sum(x[8] + x[9] for x in a),
                sum(x[0] == "broker" for x in a),
                sum(len(x[6]) for x in a),
                sum(x[12] for x in a),
                sum(len(x[6]) >= 2 for x in a),
                sum(x[4] is not None for x in a) * c["setup"],
                sum(len(x[3]) - int(x[0] == "direct") for x in a) * c["maintain"],
                exclusive / N,
                len(set(sellers)) * BUYERS / N,
            ]
        )
    return np.array(rows) / BUYERS


def recovery(x, ref):
    # First end of two consecutive non-overlapping ten-turn windows within tolerance.
    for i in range(100, 141):
        if all(
            ref[j : j + 10].mean() > 0 and x[j : j + 10].mean() >= 0.95 * ref[j : j + 10].mean()
            for j in (i, i + 10)
        ):
            return i + 20 - 100
    return None


def paired(block):
    key, group = block
    paths = {rec["arm"]: rec for rec in group}
    assert set(paths) == set(ARMS)
    assert all(x["frames"][:20] == paths["never"]["frames"][:20] for x in paths.values())
    for arm in ("shock", "port", "remove", "replace"):
        assert paths[arm]["frames"][:100] == paths["retain"]["frames"][:100]
    assert all(
        x["agents"] == y["agents"]
        for x, y in zip(paths["retain"]["frames"], paths["replace"]["frames"], strict=True)
    )
    m = {k: measures(rec) for k, rec in paths.items()}
    row = dict(zip(("seed", "case", "maintenance", "policy"), key, strict=True))
    for phase, (start, end) in PHASES.items():
        row.update(
            {
                phase + "_" + k: v
                for k, v in zip(LABELS, m["remove"][start - 1 : end].mean(axis=0), strict=True)
            }
        )
    n = m["never"]
    x = m["remove"]
    r = m["retain"]
    p = m["port"]
    for phase, s in (("early", slice(100, 120)), ("late", slice(140, 160))):
        for label, lhs, rhs in [
            ("loss", r, x),
            ("deficit", n, x),
            ("rescue", p, x),
            ("outage", r, m["shock"]),
            ("parity_loss", m["parity"], m["parity_remove"]),
            ("benefit", m["continuous"], r),
        ]:
            delta = (lhs[s] - rhs[s]).mean(axis=0)
            for i in (W, PROD, LINKS):
                row[f"{phase}_{label}_{LABELS[i]}"] = delta[i]
    for arm in ("remove", "port", "shock"):
        a = m[arm]
        ref = r if arm == "shock" else n
        gap = ref[100:, W] - a[100:, W]
        row[arm + "_recovery"] = recovery(a[:, W], ref[:, W])
        row[arm + "_loss_area"] = np.maximum(0, gap).sum()
        row[arm + "_net_loss"] = gap.sum()
    row.update(
        never_a=n[:20, PROD].mean(),
        never_w=n[100:, W].mean(),
        capacity_gap=n[99, LINKS] - x[99, LINKS],
        ready_gap=(n[80:100, READY] - x[80:100, READY]).mean(),
        investment=(x[100:120, SETUP] - n[100:120, SETUP]).sum(),
        prior_gain=(x[:100, W] - n[:100, W]).sum(),
        lifetime=(x[:, W] - n[:, W]).sum(),
        lifetime_output=(x[:, PROD] - n[:, PROD]).sum(),
        lifetime_nominal=(x[:, NOM] - n[:, NOM]).sum(),
        portable_lifetime=(p[:, W] - n[:, W]).sum(),
        continuous_lifetime=(m["continuous"][:, W] - n[:, W]).sum(),
        replacement_diff=np.abs(m["replace"] - r).max(),
        exposure_effect=(x[80:100, SHARE] - m["parity"][80:100, SHARE]).mean(),
        ramp_gap=(m["ramp"][100:120, SHARE] - m["ramp"][20:40, SHARE]).mean(),
        day_one=(r[100, W] - x[100, W]),
        outage_day_one=(r[100, W] - m["shock"][100, W]),
        ramp_adjusted=(m["ramp"][100:120, SHARE] - m["parity"][100:120, SHARE]).mean(),
        ramp_direct=(m["parity"][100:120, LINKS] - m["ramp"][100:120, LINKS]).mean(),
        never_early=n[100:120, W].mean(),
        never_late=n[140:160, W].mean(),
        parity_deficit=(n[100:120, W] - m["parity_remove"][100:120, W]).mean(),
        persistent_gap=(n[140:160, LINKS] - x[140:160, LINKS]).mean(),
        retained_lifetime=(r[:, W] - n[:, W]).sum(),
        shock_lifetime=(m["shock"][:, W] - n[:, W]).sum(),
        late_retained=r[140:, SHARE].mean(),
    )
    return row


def main(folder):
    def key(r):
        return r["seed"], r["case"], r["config"]["maintain"], r["policy"]

    writer = None
    for block in groupby(load(folder), key):
        row = paired(block)
        if writer is None:
            writer = csv.DictWriter(sys.stdout, fieldnames=row, lineterminator="\n")
            writer.writeheader()
        writer.writerow(row)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
