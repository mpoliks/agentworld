"""Fresh replication and matched learning groups."""

import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from .analyse import metrics, summary
from .run import ARMS, START, advance, initial, private, project, run, tape

GROUPS = (1, 2, 4, 8, 12, 24)


def grouped(shocks, perm, k):
    if k == 24:
        return shocks
    sh = shocks.copy()
    sh[0] = np.take_along_axis(shocks[0], perm % k, axis=1)
    return sh


def batch(first):
    seeds = range(first, first + 64)
    n = len(seeds)
    d = dict(zip(ARMS, run(seeds), strict=True))
    m = {a: metrics(x, d["always"]) for a, x in d.items()}
    out = {"seed": np.array(seeds)}
    for a, b, key in [
        ("diverse", "uniform", "found64"),
        ("prize", "risk", "all_net"),
        ("uniform", "drift", "late_net"),
        ("uniform", "central", "transition"),
    ]:
        out[f"{a}-{b}_{key}"] = m[a][key] - m[b][key]
    for a in ARMS:
        if a != "unchanged":
            for key in (
                "late_trial",
                "all_cost",
                "all_net",
                "late_net",
                "transition",
                "repeat_pass",
                "found64",
                "other_transition",
                "never_private_transition",
            ):
                out[f"{a}_{key}"] = m[a][key]
    rs = [np.random.default_rng(s) for s in seeds]
    rg = [np.random.default_rng([s, 2]) for s in seeds]
    pops = dict.fromkeys(GROUPS, initial(seeds)[0])
    fixed = np.tile(START, (n, 24, 1))
    base = np.zeros_like(d["always"])
    x = {k: np.zeros_like(base) for k in GROUPS}
    for k in GROUPS:
        out[f"{k}_distinct"] = np.zeros(n)
        out[f"{k}_copy"] = np.zeros(n)
    for g in range(193):
        scene = tape(rs, 24 if g == 192 else 6)
        shocks = np.stack([r.random((8, 24)) for r in rs], axis=1)
        perm = np.stack([r.permutation(24) for r in rg])
        base[:, g, :4] = project.play(fixed, scene, "team", need=1)[1][:, :4]
        for k in GROUPS:
            p = pops[k]
            score, mm = project.play(p, scene, "team", need=2)
            x[k][:, g, :4] = mm[:, :4]
            x[k][:, g, 4] = private(p).mean(axis=1)
            if g == 192:
                clones = np.stack(
                    [
                        project.play(
                            np.broadcast_to(p[:, j : j + 1, :], p.shape), scene, "team", need=2
                        )[1][:, 0]
                        for j in range(24)
                    ]
                )
                out[f"{k}_mixed"] = mm[:, 0]
                out[f"{k}_clone"] = clones.mean(axis=0)
                out[f"{k}_best"] = clones.max(axis=0)
                out[f"{k}_mix_gain"] = mm[:, 0] - clones.mean(axis=0)
                continue
            code = p @ np.array([4096, 1024, 256, 16, 1])
            out[f"{k}_distinct"] += (
                1 + np.count_nonzero(np.diff(np.sort(code, axis=1), axis=1), axis=1)
            ) / 192
            if g < 191:
                sh = grouped(shocks, perm, k)
                idx = (sh[0] * 24).astype(int)
                out[f"{k}_copy"] += (score[np.arange(n)[:, None], idx] > score).mean(axis=1) / 191
                pops[k] = advance(p, np.full((n, 24), 2), score, sh, "uniform")[0]
    for k, a in [(1, "central"), (24, "uniform")]:
        np.testing.assert_array_equal(x[k][:, :, :5], d[a][:, :, :5])
    for k in GROUPS:
        result = metrics(x[k], d["always"])
        for field in ("transition", "late_net", "repeat_pass"):
            out[f"{k}_{field}"] = result[field]
    out["stable_advantage"] = (
        metrics(d["unchanged"], base)["late_net"] - metrics(base, base)["late_net"]
    )
    out["stable_pass"] = metrics(d["unchanged"], base)["transition"]
    return out


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    with ProcessPoolExecutor(2) as pool:
        a, b = pool.map(batch, [929100, 929164])
    results = {name: np.concatenate([a[name], b[name]]) for name in a}
    with (folder / "repeat.csv").open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(results)
        w.writerows(zip(*results.values(), strict=True))
    with (folder / "repeat_summary.csv").open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            ["metric", "mean", "se", "low", "high", "median", "positive", "ties", "negative"]
        )
        for i, name in enumerate(list(results)[1:]):
            w.writerow([name, *summary(results[name], i < 3)])
