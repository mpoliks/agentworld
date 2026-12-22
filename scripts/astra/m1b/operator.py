"""Launch, resume, check and export M1B on the Tensorbook. Operator approval required.

    python -m scripts.astra.m1b.operator launch smoke --operator-approved
    python -m scripts.astra.m1b.operator launch pilot --operator-approved
    python -m scripts.astra.m1b.operator gate                  # accuracy minimum, then size
    python -m scripts.astra.m1b.operator launch study --operator-approved
    python -m scripts.astra.m1b.operator status
    python -m scripts.astra.m1b.operator export study
    python -m scripts.astra.m1b.operator reanalyse <export directory>

A launch resumes from saved replies. Create a file named STOP in the batch folder to halt it.
The study cannot start unless the sealed pilot passes the gate under identical code.
"""

import argparse
import csv
import fcntl
import hashlib
import json
import math
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from scripts.astra.m1.economy import ledger
from scripts.astra.m1.operator import digest, git, store, write_once
from scripts.astra.m1.runtime import BUILD, MODEL, call
from scripts.astra.m1.runtime import flags as m1_flags
from scripts.astra.m1b import study
from scripts.local_llama import LocalConnection, worker
from scripts.open_models import CACHE, ROOT
from scripts.open_models import verify as verify_weights

HERE = Path(__file__).resolve().parent
BASE = ROOT / ".agentworld" / "m1b"
EXPORT = ROOT / "outputs/astra/m1b"
STAGES = ("smoke", "pilot", "study")
SLOTS, CONTEXT = 4, 4096  # sheets run four at a time; decisions run one at a time, as in M1
INPUTS = (
    "scripts/astra/m1b/study.py",
    "scripts/astra/m1b/controls.py",
    "scripts/astra/m1b/operator.py",
    "scripts/astra/m1/cases.py",
    "scripts/astra/m1/economy.py",
    "scripts/astra/m1/score.py",
    "scripts/astra/m1/operator.py",
    "scripts/astra/m1/runtime.py",
    "scripts/astra/m1/ledger.mjs",
    "scripts/astra/cycle8/static.mjs",
    "scripts/local_llama.py",
    "scripts/open_models.py",
    "docs/plans/m1b_working_space.md",
    "docs/plans/m1b_written_steps.md",
)


def batch(stage):
    return BASE / f"m1b-gemma4-cuda-{stage}"


def sources():
    return {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in INPUTS}


def flags():
    """M1's flags with four slots, each keeping M1's 4,096-token context."""
    out = m1_flags("cuda")
    out[out.index("--parallel") + 1] = str(SLOTS)
    out[out.index("--ctx-size") + 1] = str(SLOTS * CONTEXT)
    return out


def connect(client):
    return LocalConnection(client.path)


def server_running():
    found = subprocess.run(["pgrep", "-x", "llama-server"], capture_output=True, check=False)
    return found.returncode == 0


def checksum(meta, records):
    """Seal a batch. Sorted, because parallel sheets arrive in no fixed order."""
    return digest([meta, {k: records[k] for k in sorted(records)}])


def receipt(root, c):
    data = json.loads((root / (c["id"] + ".json")).read_text())
    if data["case"] != c or data["digest"] != digest([data["case"], data["response"]]):
        raise ValueError(f"Changed case or response: {c['id']}")
    return data["response"]


def requests(stage, n, records):
    """Yield every request in run order. Decisions are built from the sheets in `records`."""
    sheet_keys, decision_keys = study.keys(stage, n)
    yield from map(study.request, sheet_keys)
    for key in decision_keys:
        sheet = None
        if key[4] in study.SOURCE:
            c = study.request((*key[:4], study.SOURCE[key[4]]))
            sheet = study.parse(c, records[c["id"]]["raw"])[1]
        yield study.request(key, sheet)


def verify(stage):
    """Re-derive every request, check each receipt, and match the sealed checksum."""
    root = batch(stage)
    meta = json.loads((root / "manifest.json").read_text())
    if meta["source_sha256"] != sources() or meta["stage"] != stage:
        raise ValueError(f"{stage}: code or protocol changed since the run")
    records = {}
    for c in requests(stage, meta["blocks"], records):
        records[c["id"]] = receipt(root, c)
    saved = {p.stem for p in root.glob("*.json")} - {"manifest", "complete"}
    if saved != set(records):
        raise ValueError("Unexpected case files")
    seal = checksum(meta, records)
    if json.loads((root / "complete.json").read_text()) != seal:
        raise ValueError("Archive checksum mismatch")
    return {**meta, "archive_sha256": seal}, records


def decide():
    """Apply the fixed pilot gate, then size the study."""
    meta, records = verify("pilot")
    srows, crows = study.evaluate("pilot", records)
    result = {"pilot_archive_sha256": meta["archive_sha256"], **study.gate(srows, crows)}
    if result["go"]:
        result["sizing"] = study.size(crows)
        result["go"] = result["sizing"]["blocks"] is not None
    return meta, result


def run(stage, n, root, client, total):
    """Answer what is missing: independent sheets in parallel, then decisions in sequence."""
    records, start, fresh = {}, time.monotonic(), 0

    def one(c):
        if (root / "STOP").exists():
            raise RuntimeError("Stop requested")
        r = call(connect(client), c["payload"])
        store(root, c, r)
        return r

    def saved(c, r, phase):
        nonlocal fresh
        records[c["id"]] = r
        fresh += 1
        if fresh % 25 == 0 or len(records) == total:
            each = (time.monotonic() - start) / fresh
            print(f"{stage} {len(records)}/{total} {phase} {each:.2f}s/request", flush=True)

    todo = []
    for c in map(study.request, study.keys(stage, n)[0]):
        if (root / (c["id"] + ".json")).exists():
            records[c["id"]] = receipt(root, c)
        else:
            todo.append(c)
    with ThreadPoolExecutor(SLOTS) as pool:
        jobs = {pool.submit(one, c): c for c in todo}
        try:
            for job in as_completed(jobs):
                saved(jobs[job], job.result(), "sheets")
        except BaseException:
            pool.shutdown(cancel_futures=True)
            raise
    start, fresh = time.monotonic(), 0
    for c in requests(stage, n, records):
        if c["id"] in records:
            continue
        if (root / (c["id"] + ".json")).exists():
            records[c["id"]] = receipt(root, c)
        else:
            saved(c, one(c), "decisions")
    return records


def launch(stage, approved):
    if not approved:
        raise ValueError("Explicit operator approval required")
    n, prior = None, None
    if stage != "smoke":
        if git("status", "--porcelain", "--", *INPUTS):
            raise ValueError("Commit the protocol and code before this stage")
        if stage == "pilot":
            prior, records = verify("smoke")
            srows, crows = study.evaluate("smoke", records)
            if any(r["status"] != "valid" for r in [*srows, *crows]):
                raise RuntimeError("Smoke test had an invalid reply; review before the pilot")
        else:
            prior, result = decide()
            if not result["go"]:
                raise RuntimeError("Pilot did not pass the gate; no study")
            n = result["sizing"]["blocks"]
    root = batch(stage)
    if (root / "complete.json").exists() or (root / "STOP").exists():
        raise RuntimeError("Closed or stopped batch")
    root.mkdir(exist_ok=True, parents=True)
    if any(root.glob("*.partial")):
        raise RuntimeError("Inspect partial receipt before resuming")
    with (BASE / "operator.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if server_running():
            raise RuntimeError("Another model server is running")
        weights = CACHE / MODEL.filename
        verify_weights(weights, MODEL)
        with worker(weights, root / f"{time.time_ns()}.log", flags()) as (client, template):
            props = client.query("/props")
            if (props["total_slots"], props["default_generation_settings"]["n_ctx"]) != (
                SLOTS,
                CONTEXT,
            ):
                raise RuntimeError("Unexpected slots or context")
            total = study.PER_BLOCK * (n or len(study.blocks(stage)))
            meta = {
                "stage": stage,
                "evidence": f"M1B MODEL DECISIONS / cuda / {stage}",
                "blocks": n or len(study.blocks(stage)),
                "requests": total,
                "revision": git("rev-parse", "HEAD"),
                "build": BUILD,
                "flags": flags(),
                "model": MODEL.filename,
                "model_sha256": MODEL.sha256,
                "template_sha256": digest(template),
                "ledger_sha256": ledger()[1],
                "source_sha256": sources(),
            }
            if prior and prior["template_sha256"] != meta["template_sha256"]:
                raise ValueError("Changed chat template")
            path = root / "manifest.json"
            if path.exists():
                if json.loads(path.read_text()) != meta:
                    raise ValueError("Different resume manifest")
            else:
                write_once(path, meta)
            records = run(stage, n, root, client, total)
        write_once(root / "complete.json", checksum(meta, records))
    print(f"{stage} complete: {total} requests", flush=True)


# --- export -----------------------------------------------------------------


def write_rows(path, rows, evidence):
    with path.open("x", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["evidence", *rows[0]], lineterminator="\n")
        w.writeheader()
        w.writerows({"evidence": evidence, **r} for r in rows)


def read_rows(path, evidence):
    text = {"role", "task", "status", "choice"}
    whole = {"block", "price", "fee", "position", "prompt_tokens", "completion_tokens"}
    rows = []
    with path.open(newline="") as f:
        for record in csv.DictReader(f):
            if record.pop("evidence") != evidence:
                raise ValueError("Mixed evidence")
            row = {}
            for k, v in record.items():
                if v in ("", "True", "False"):
                    row[k] = {"": None, "True": True, "False": False}[v]
                else:
                    row[k] = v if k in text else int(v) if k in whole else float(v)
            rows.append(row)
    return rows


def export(stage, dest=None):
    meta, records = verify(stage)
    srows, crows = study.evaluate(stage, records, meta["blocks"])
    dest = dest or EXPORT / batch(stage).name
    dest.mkdir(parents=True)
    write_rows(dest / "sheets.csv", srows, meta["evidence"])
    write_rows(dest / "decisions.csv", crows, meta["evidence"])
    report = {**meta, **study.summarise(srows, crows), "requests": meta["requests"]}
    if stage == "pilot":
        report["decision"] = decide()[1]
    (dest / "summary.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    return report


def differences(a, b, path=""):
    """Compare reports, allowing only floating-point noise between machines."""
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            return [path or "keys"]
        return [d for k in a for d in differences(a[k], b[k], f"{path}/{k}")]
    if isinstance(a, float) and isinstance(b, (int, float)) and not isinstance(b, bool):
        return [] if math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9) else [path]
    return [] if a == b else [path]


def reanalyse(dest):
    saved = json.loads((dest / "summary.json").read_text())
    rows = [read_rows(dest / f, saved["evidence"]) for f in ("sheets.csv", "decisions.csv")]
    planned = study.keys(saved["stage"], saved["blocks"])
    for got, keys in zip(rows, planned, strict=True):
        seen = [(r["block"], r["price"], r["role"], r["fee"], r["task"]) for r in got]
        if sorted(seen) != sorted(keys):
            raise ValueError("Missing, duplicate or unexpected rows")
    report = json.loads(json.dumps(study.summarise(*rows)))
    bad = differences(report, {k: saved[k] for k in report})
    if bad:
        raise ValueError(f"Summary mismatch: {bad[:5]}")
    return report


def status():
    for stage in STAGES:
        root = batch(stage)
        if (root / "manifest.json").exists():
            total = json.loads((root / "manifest.json").read_text())["requests"]
            files = [p for p in root.glob("*-*.json")]
            state = "complete" if (root / "complete.json").exists() else "in progress"
            age = time.time() - max((p.stat().st_mtime for p in files), default=time.time())
            print(f"{stage}: {len(files)}/{total} {state}, last reply {age / 60:.1f}m ago")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("action", choices=("launch", "gate", "status", "export", "reanalyse"))
    parser.add_argument("target", nargs="?")
    parser.add_argument("--operator-approved", action="store_true")
    args = parser.parse_args()
    if args.action in ("launch", "export") and args.target not in STAGES:
        parser.error(f"choose a stage: {', '.join(STAGES)}")
    if args.action == "launch":
        launch(args.target, args.operator_approved)
    elif args.action == "gate":
        print(json.dumps(decide()[1], indent=2))
    elif args.action == "status":
        status()
    elif args.action == "export":
        export(args.target)
    else:
        reanalyse(Path(args.target))
        print("Export reproduces its summary")


if __name__ == "__main__":
    main()
