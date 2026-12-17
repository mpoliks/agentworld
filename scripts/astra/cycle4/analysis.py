"""Generate individual and seed summaries from the immutable CPU archives."""

import gzip
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def metrics(rec):
    frames = rec["frames"]
    network = rec["panel"] == "network"
    assert len(frames) == (160 if network else 120)

    def array(k):
        return np.array([[x[k] for x in f["rows"]] for f in frames])

    w = array("w")
    made = np.array([[r["seller"] is not None for r in f["rows"]] for f in frames], float)
    links = np.array([[len(x["end"]) for x in f["rows"]] for f in frames])
    ready = array("ready")
    paid = array("paid")
    setup = array("setup")
    maintenance = array("maintenance")
    meta = {k: rec[k] for k in ("panel", "seed", "kind", "h", "arch", "arm") if k in rec}
    df = pd.DataFrame(
        {
            "buyer": np.arange(8),
            **meta,
            "w": w.sum(0),
            "private": (w - paid).sum(0),
            "nominal": paid.sum(0),
            "units": made.sum(0),
            "links": links.mean(0),
            "ready": ready.mean(0),
            "setup": setup.sum(0),
            "maintenance": maintenance.sum(0),
            "late": w[-20:].mean(0),
            "late_units": made[-20:].mean(0),
            "late_links": links[-20:].mean(0),
        }
    )
    if network:
        post = frames[100:]
        for k, x in [
            ("early", w),
            ("early_units", made),
            ("early_ready", ready),
            ("early_links", links),
        ]:
            df[k] = x[100:120].mean(0)
        df["overhead"] = sum(f["overhead"] for f in post) / 8
        df["formed"] = int(any(f["willBuild"] for f in post))
        df["public_size"] = len(post[0]["file"])
        df["post_net"] = w[100:].sum(0)
        df["post_units"] = made[100:].sum(0)
        df["post_setup"] = setup[100:].sum(0)
        df["early_rebuild"] = setup[100:120].sum(0)
        df["shared_turns"] = sum(f["shared"] for f in post)
        df["record_overlap"] = np.mean(
            [
                len(set(f["records"].get("A", [])) & set(f["records"].get("B", [])))
                for f in frames[20:100]
            ]
        )
        for route in ["direct", "search", "A", "B", "C", "clone", "open"]:
            df[route] = np.array([[r["route"] == route for r in f["rows"]] for f in post]).mean(0)
    else:
        down = np.array([f["e"] > 0 for f in frames])
        start = down & ~np.roll(down, 1)
        # Exclude first period from repair starts. Measure up to three restored turns.
        restored = np.zeros(len(down), bool)
        for t in np.flatnonzero(~down & np.roll(down, 1)):
            if t:
                restored[t : t + 3] = True
        restored &= ~down
        gap = np.array(rec["uninterrupted"]) - w
        df["disruptions"] = start.sum()
        df["down_turns"] = down.sum()
        df["lost"] = gap.sum(0)
        df["recovery_loss"] = gap[restored].sum(0)
        df["recovery_work"] = setup[restored].sum(0)
        df["down_work"] = setup[down].sum(0)
        df["down_units"] = made[down].sum(0)
        df["onset_units"] = made[start].sum(0)
        df["onset_w"] = w[start].sum(0)
        df["up_links"] = links[~down].mean(0)
        df["up_ready"] = ready[~down].mean(0)
        df["up_maintenance"] = maintenance[~down].sum(0)
        df["uninterrupted"] = np.array(rec["uninterrupted"]).sum(0)
        for k in ["truth", "subjective"]:
            for name, val in rec[k].items():
                df[k + "_" + name] = val
    return df


def process(src, out):
    plan = json.loads((src / "manifest.json").read_text())
    out.mkdir()
    (out / "manifest.json").write_bytes((src / "manifest.json").read_bytes())
    for seed in range(plan["start"], plan["start"] + plan["n"]):
        p = src / f"{seed}.jsonl.gz"
        assert hashlib.sha256(p.read_bytes()).hexdigest() == plan["hashes"][str(seed)]
        rows = {"risk": [], "network": []}
        with gzip.open(p, "rb") as f:
            for line in f:
                rec = json.loads(line)
                assert rec["seed"] == seed
                rows[rec["panel"]].append(metrics(rec))
        for panel, keys, count in [
            ("risk", ["seed", "h", "kind"], 72),
            ("network", ["seed", "arch", "arm"], 33),
        ]:
            df = pd.concat(rows[panel], ignore_index=True)
            assert len(df) == 8 * count and not df.duplicated(keys + ["buyer"]).any()
            assert np.isfinite(df.select_dtypes("number")).all().all()
            for typ, data in [
                ("individual", df),
                (
                    "means",
                    df.drop(columns="buyer").groupby(keys, as_index=False).mean(numeric_only=True),
                ),
            ]:
                dest = out / f"{panel}-{typ}.csv"
                data.to_csv(
                    dest, index=False, float_format="%.10g", header=not dest.exists(), mode="a"
                )


if __name__ == "__main__":
    process(Path(sys.argv[1]), Path(sys.argv[2]))
