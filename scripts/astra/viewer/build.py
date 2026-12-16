"""Build an offline two-path viewer, keeping raw trajectories local."""

import argparse
import gzip
import json
from pathlib import Path

from scripts.astra.passive.batch import digest, replay


def build(src, seed, case, kind, dest):
    archive = src / f"{seed}.jsonl.gz"
    if digest(archive) != json.loads((src / "index.json").read_text())[archive.name]:
        raise ValueError("Archive checksum mismatch")
    paths = {}
    with gzip.open(archive, "rb") as f:
        for line in f:
            rec = json.loads(line)
            if (rec["seed"], rec["case"], rec["policy"]) == (seed, case, kind):
                paths[str(rec["config"]["maintain"]) + rec["arm"]] = replay(rec)
    if len(paths) != 20:
        raise ValueError("Expected 20 matched trajectories")
    template = Path(__file__).with_name("replay.html").read_text()
    data = {"seed": seed, "case": case, "kind": kind, "paths": paths}
    with dest.open("x") as f:
        f.write(
            template.replace(
                "__TRACE__", json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
            )
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("src", type=Path)
    p.add_argument("seed", type=int)
    p.add_argument("case")
    p.add_argument("kind")
    p.add_argument("dest", type=Path)
    build(**vars(p.parse_args()))
