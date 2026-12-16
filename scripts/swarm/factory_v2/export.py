"""Copy a finished batch's small result files into the repo so collaborators can analyse them.

    .venv/bin/python -m scripts.swarm.factory_v2.export stage1-gemma4 stage2-gemma4

Reads `.agentworld/runs/factory-v2/<batch>/` (never writes there) and writes
`outputs/factory/<batch>/`:

- `plan.json`: the batch design (arms, rules, seeds);
- `s<seed>/summary.json`: per-arm, per-window metrics;
- `s<seed>/manifest.json`: pinned source, prompt and schema hashes;
- `index.json`: the exported seeds and the SHA-256 of every file (identical to its source).

Only seeds with a `summary.json` are exported. Raw round files stay on the GPU machine.
An existing export is never overwritten with different content.
"""

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

from scripts.swarm.factory_v2.study import OUT

EXPORT = Path(__file__).resolve().parents[3] / "outputs" / "factory"
SEED_FILES = ("summary.json", "manifest.json")


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def files(src):
    if not (src / "plan.json").exists():
        raise SystemExit(f"{src}: no plan.json")
    yield src / "plan.json", Path("plan.json")
    for seed in sorted(src.glob("s*/summary.json")):
        for name in SEED_FILES:
            path = seed.parent / name
            if not path.exists():
                raise SystemExit(f"{path}: missing")
            yield path, Path(seed.parent.name) / name


def export(batch, src_root=OUT, dst_root=EXPORT):
    src, dst = src_root / batch, dst_root / batch
    if dst.resolve().is_relative_to(src_root.resolve()):
        raise SystemExit("refusing to export into the run directory")
    pairs = list(files(src))
    for path, rel in pairs:
        target = dst / rel
        if target.exists() and target.read_bytes() != path.read_bytes():
            raise SystemExit(f"{target}: exists with different content; use a new batch name")
    index = {}
    for path, rel in pairs:
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copyfile(path, target)
        index[str(rel)] = sha256(target)
    seeds = sorted(int(p.parent.name[1:]) for p in src.glob("s*/summary.json"))
    meta = {"batch": batch, "seeds": seeds, "files": index}
    (dst / "index.json").write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n")
    return meta


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("batches", nargs="+")
    args = parser.parse_args()
    for batch in args.batches:
        meta = export(batch)
        print(f"{batch}: seeds {meta['seeds']}, {len(meta['files'])} files -> {EXPORT / batch}")


if __name__ == "__main__":
    sys.exit(main())
