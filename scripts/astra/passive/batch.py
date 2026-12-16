"""One gzip JSONL per matched seed. Never resume into a completed directory."""

import argparse
import gzip
import hashlib
import json
import subprocess
from dataclasses import asdict, replace
from pathlib import Path

from scripts.astra.passive.market import ARMS, FIELDS, POLICIES, Rules, simulate

BASE = Rules()
CASES = {
    "base": BASE,
    "stable": replace(BASE, lapse=0.0),
    "scarce": replace(BASE, ready=0.35),
    "abundant": replace(BASE, ready=0.95),
    "cheap": replace(BASE, setup=2),
    "costly": replace(BASE, setup=8),
    "highfee": replace(BASE, fee=6),
    "fast": replace(BASE, lapse=0.45),
    "slack": replace(BASE, budget=14),
}
DISCOVERY = range(75001, 75017)


def encode(x):
    return json.dumps(x, separators=(",", ":"), sort_keys=True, allow_nan=False).encode() + b"\n"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def records(seed, cases):
    for case in cases:
        for maintenance in (1, 0):
            c = replace(CASES[case], maintain=maintenance)
            for kind in POLICIES:
                for arm in ARMS:
                    yield {
                        "seed": seed,
                        "case": case,
                        "config": asdict(c),
                        "policy": kind,
                        "arm": arm,
                        "frames": list(simulate(seed, c, kind, arm)),
                    }


def run(folder, seeds, cases):
    folder.mkdir()
    manifest = {
        "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "seeds": list(seeds),
        "cases": list(cases),
        "fields": FIELDS,
        "hashes": {f.name: digest(f) for f in Path(__file__).parent.glob("*.py")},
    }
    (folder / "plan.json").write_bytes(encode(manifest))
    hashes = {}
    for seed in seeds:
        dest = folder / f"{seed}.jsonl.gz"
        with gzip.GzipFile(str(dest), "xb", compresslevel=2, mtime=0) as f:
            for rec in records(seed, cases):
                f.write(encode(rec))
        hashes[dest.name] = digest(dest)
        print(seed, flush=True)
    (folder / "index.json").write_bytes(encode(hashes))


def load(folder):
    plan = json.loads((folder / "plan.json").read_bytes())
    index = json.loads((folder / "index.json").read_bytes())
    for seed in plan["seeds"]:
        src = folder / f"{seed}.jsonl.gz"
        assert digest(src) == index[src.name]
        with gzip.open(src, "rb") as f:
            for line in f:
                rec = json.loads(line)
                assert rec["seed"] == seed
                yield rec


def replay(rec):
    frames = list(simulate(rec["seed"], Rules(**rec["config"]), rec["policy"], rec["arm"]))
    if frames != rec["frames"]:
        raise ValueError("Divergent replay")
    return frames


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    run(args.out, DISCOVERY, list(CASES))
