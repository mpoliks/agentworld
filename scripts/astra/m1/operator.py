"""Explicit human launch only. Offline planning never calls a server."""

import argparse
import fcntl
import hashlib
import json
import subprocess
import time

from scripts.open_models import ROOT

from .cases import cases
from .economy import HERE, ledger
from .runtime import BUILD, DEVICES, MODEL, call, flags, worker
from .score import parse

BASE = ROOT / ".agentworld" / "m1"
PHASES = ("smoke", "pilot", "study")


def digest(x):
    return hashlib.sha256(json.dumps(x, ensure_ascii=True, allow_nan=False).encode()).hexdigest()


def plan(stage):
    cells = list(cases(stage))
    if len({c["payload"]["seed"] for c in cells}) != len(cells):
        raise ValueError("seed collision")
    return cells


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def review(revision):
    if revision != git("rev-parse", "HEAD"):
        raise ValueError("Use the exact reviewed checkout")
    git("merge-base", "--is-ancestor", revision, "origin/main")
    if git(
        "status",
        "--porcelain",
        "--",
        "scripts/astra/m1",
        "scripts/astra/cycle8/static.mjs",
        "scripts/local_llama.py",
        "scripts/open_models.py",
        "docs/plans/m1_margin_swap.md",
    ):
        raise ValueError("Modified study inputs")


def write_once(path, data):
    temp = path.with_suffix(".partial")
    if path.exists() or temp.exists():
        raise FileExistsError(path)
    temp.write_text(json.dumps(data, allow_nan=False) + "\n")
    temp.replace(path)


def sources():
    files = [
        *HERE.glob("*.py"),
        HERE / "ledger.mjs",
        HERE.parent / "cycle8/static.mjs",
        ROOT / "scripts/open_models.py",
        ROOT / "scripts/local_llama.py",
        ROOT / "docs/plans/m1_margin_swap.md",
    ]
    return {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)
    }


def manifest(stage, backend, revision, cells, template):
    return {
        "stage": stage,
        "backend": backend,
        "revision": revision,
        "build": BUILD,
        "source_sha256": sources(),
        "flags": flags(backend),
        "model": MODEL.filename,
        "model_sha256": MODEL.sha256,
        "template_sha256": digest(template),
        "plan_sha256": digest(cells),
        "ledger_sha256": ledger()[1],
        "requests": len(cells),
        "evidence": f"M1 MODEL DECISIONS / {backend} / {stage}",
    }


def check_receipt(root, c):
    data = json.loads((root / (c["id"] + ".json")).read_text())
    if data["case"] != c or data["digest"] != digest([data["case"], data["response"]]):
        raise ValueError("Changed case or response")
    return data["response"]


def store(root, c, r):
    write_once(root / (c["id"] + ".json"), {"case": c, "response": r, "digest": digest([c, r])})


def collect(root, cells):
    expected = {c["id"] for c in cells}
    if {
        p.stem for p in root.glob("*.json") if p.name not in ("manifest.json", "complete.json")
    } != expected:
        raise ValueError("Incomplete or unexpected case set")
    return {c["id"]: check_receipt(root, c) for c in cells}


def verify_batch(root, stage, backend):
    meta = json.loads((root / "manifest.json").read_text())
    cells = plan(stage)
    if (
        meta["stage"] != stage
        or meta["backend"] != backend
        or meta["model_sha256"] != MODEL.sha256
        or meta["build"] != BUILD
        or meta["source_sha256"] != sources()
        or meta["flags"] != flags(backend)
        or meta["plan_sha256"] != digest(cells)
        or meta["ledger_sha256"] != ledger()[1]
    ):
        raise ValueError("Protocol mismatch")
    records = collect(root, cells)
    if json.loads((root / "complete.json").read_text()) != digest([meta, records]):
        raise ValueError("Archive checksum mismatch")
    meta["archive_sha256"] = digest([meta, records])
    return meta, records


def batch(stage, backend):
    return BASE / f"m1-gemma4-{backend}-{stage}"


def launch(stage, backend, revision, approved):
    if not approved:
        raise ValueError("Explicit operator approval required")
    review(revision)
    root = batch(stage, backend)
    cells = plan(stage)
    if (root / "complete.json").exists() or (root / "STOP").exists():
        raise RuntimeError("Closed or stopped batch")
    if root.exists() and any(root.glob("*.partial")):
        raise RuntimeError("Inspect partial receipt before resuming")
    if stage != "smoke":
        previous = PHASES[PHASES.index(stage) - 1]
        prev, records = verify_batch(batch(previous, backend), previous, backend)
        if prev["revision"] != revision:
            raise ValueError("Repeat review after change")
        valid = sum(parse(c, records[c["id"]]["raw"])[0] == "valid" for c in plan(previous))
        if valid < len(records) * 0.98:
            raise RuntimeError("Preceding stage failed validity gate")
    root.mkdir(exist_ok=True, parents=True)
    with (BASE / "operator.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with worker(backend, root) as (client, props, start):
            meta = manifest(stage, backend, revision, cells, props["chat_template"])
            if stage != "smoke" and meta["template_sha256"] != prev["template_sha256"]:
                raise ValueError("Changed chat template")
            path = root / "manifest.json"
            if path.exists():
                if json.loads(path.read_text()) != meta:
                    raise ValueError("Different resume manifest")
            else:
                write_once(path, meta)
            for c in cells:
                if (root / "STOP").exists():
                    raise RuntimeError("Stop requested")
                if (root / (c["id"] + ".json")).exists():
                    r = check_receipt(root, c)
                else:
                    if backend == "metal" and time.monotonic() - start > 240:
                        raise RuntimeError("Metal window complete. Review before resumption.")
                    r = call(client, c["payload"])
                    store(root, c, r)
                if (stage == "smoke" or backend == "metal") and parse(c, r["raw"])[0] != "valid":
                    raise RuntimeError("Invalid reply preserved. Halt for review.")
        records = collect(root, cells)
        write_once(root / "complete.json", digest([meta, records]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["plan", "launch", "export"])
    parser.add_argument("stage", choices=PHASES)
    parser.add_argument("--backend", choices=DEVICES)
    parser.add_argument("--reviewed-revision")
    parser.add_argument("--operator-approved", action="store_true")
    args = parser.parse_args()
    if args.action == "plan":
        for c in plan(args.stage):
            print(json.dumps(c))
        return
    if not args.backend:
        parser.error("Choose a backend")
    if args.action == "launch":
        try:
            launch(args.stage, args.backend, args.reviewed_revision, args.operator_approved)
        except Exception as exc:
            if BASE.exists():
                write_once(
                    BASE / f"error-{args.backend}-{args.stage}-{time.time_ns()}.json",
                    {"type": type(exc).__name__, "detail": str(exc)[:500]},
                )
            raise
    else:
        from .analysis import export

        root = batch(args.stage, args.backend)
        meta, records = verify_batch(root, args.stage, args.backend)
        export(args.stage, records, ROOT / "outputs/astra/m1/model" / root.name, meta)


if __name__ == "__main__":
    main()
