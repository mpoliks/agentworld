"""Export one validated replay to a fresh local JSON file for a viewer."""

import argparse
import gzip
import json
from pathlib import Path

from scripts.astra.passive.batch import digest, encode, replay


def export(src, dest, seed, case, policy, arm, maintenance):
    plan = json.loads((src / "plan.json").read_text())
    path = src / f"{seed}.jsonl.gz"
    if digest(path) != json.loads((src / "index.json").read_text())[path.name]:
        raise ValueError("Checksum mismatch")
    with gzip.open(path, "rb") as f:
        for line in f:
            rec = json.loads(line)
            if (rec["seed"], rec["case"], rec["policy"], rec["arm"], rec["config"]["maintain"]) != (
                seed,
                case,
                policy,
                arm,
                maintenance,
            ):
                continue
            replay(rec)
            rec["fields"] = plan["fields"]
            rec["commit"] = plan["commit"]
            rec["initial_links"] = [a[2] for a in rec["frames"][0]["agents"]]
            with dest.open("xb") as dst:
                dst.write(encode(rec))
            return
    raise KeyError("Unknown trajectory")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("src", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("seed", type=int)
    p.add_argument("case")
    p.add_argument("policy")
    p.add_argument("arm")
    p.add_argument("maintenance", type=int)
    export(**vars(p.parse_args()))
