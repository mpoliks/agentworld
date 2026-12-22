"""Corrected M1, second attempt. Offline audit by default. Launch needs operator approval."""

import argparse
import csv
import fcntl
import hashlib
import json
import subprocess
from collections import defaultdict
from pathlib import Path

from scripts.astra.m1 import operator as op
from scripts.astra.m1.analysis import summarize
from scripts.astra.m1.economy import ledger
from scripts.astra.m1.score import score
from scripts.open_models import ROOT

from .cases import ARMS, BLOCKS, audit_seeds, plan, question_result

HERE = Path(__file__).resolve().parent
BASE = ROOT / ".agentworld" / "m1_corrected2"
DOC = ROOT / "docs/plans/m1_corrected2.md"
STAGES = tuple(BLOCKS)


def batch(stage):
    return BASE / f"m1corrected2-gemma4-cuda-{stage}"


def evaluate(stage, records, arms=ARMS):
    cells = plan(stage, arms)
    if set(records) != {c["id"] for c in cells}:
        raise ValueError("Incomplete or unexpected records")
    if stage == "comprehension":
        rows = []
        good = defaultdict(int)
        for c in cells:
            r = question_result(c, records[c["id"]]["raw"])
            key = (c["arm"], c["role"], c["price"])
            good[key] += int(r["margin_correct"])
            rows.append({**{k: c[k] for k in ("block", "arm", "role", "price")}, **r})
        # Each format has its own gate. Primitives decides the study, so it must pass.
        clear = [
            arm
            for arm in ARMS
            if all(r["maker_correct"] for r in rows if r["arm"] == arm)
            and min(v for k, v in good.items() if k[0] == arm) >= 7
        ]
        return rows, {
            "passed": "primitives" in clear,
            "arms": clear,
            "maker_correct": sum(r["maker_correct"] for r in rows),
            "margin_correct": sum(r["margin_correct"] for r in rows),
            "margin_by_cell": {"-".join(map(str, k)): v for k, v in sorted(good.items())},
        }
    groups = defaultdict(dict)
    for c in cells:
        groups[c["block"], c["arm"], c["goal"], c["price"]][c["role"], c["task"]] = (
            c,
            records[c["id"]],
        )
    book, h = ledger()
    rows = [score(group, book) for group in groups.values()]
    result = summarize(rows, h)
    result["passed"] = result["valid_fraction"] >= (1 if stage == "smoke" else 0.98)
    if stage != "study" or not result["passed"]:
        result.pop("paired")
    return rows, result


def metadata(stage, revision, template_digest, arms):
    meta = op.manifest(stage, "cuda", revision, plan(stage, arms), "")
    meta["arms"] = list(arms)
    meta["template_sha256"] = template_digest
    meta["evidence"] = f"M1 CORRECTED 2 / Gemma Tensorbook CUDA / {stage}"
    first = [ROOT / "scripts/astra/m1_corrected/cases.py", ROOT / "docs/plans/m1_corrected.md"]
    for path in [*HERE.glob("*.py"), DOC, *first]:
        meta["source_sha256"][str(path.relative_to(ROOT))] = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
    return meta


def verify(stage, revision, template=None, arms=ARMS):
    root = batch(stage)
    meta = json.loads((root / "manifest.json").read_text())
    if template is not None and meta["template_sha256"] != template:
        raise ValueError("Template mismatch")
    if meta != metadata(stage, revision, meta["template_sha256"], arms):
        raise ValueError("Changed inputs or revision")
    records = op.collect(root, plan(stage, arms))
    checksum = op.digest([meta, records])
    if json.loads((root / "complete.json").read_text()) != checksum:
        raise ValueError("Archive checksum mismatch")
    return {**meta, "archive_sha256": checksum}, records


def prerequisites(stage, revision):
    """The server template and the formats that passed comprehension, once every gate is met."""
    template, arms = None, ARMS
    for earlier in STAGES[: STAGES.index(stage)]:
        meta, records = verify(earlier, revision, template, arms)
        template = meta["template_sha256"]
        report = evaluate(earlier, records, arms)[1]
        if not report["passed"]:
            raise RuntimeError(f"{earlier} gate failed. Stop for review.")
        if earlier == "comprehension":
            arms = tuple(report["arms"])
    return template, arms


def server_running():
    return (
        subprocess.run(["pgrep", "-x", "llama-server"], check=False, capture_output=True).returncode
        == 0
    )


def launch(stage, revision, approved):
    if not approved:
        raise ValueError("Operator approval required")
    op.review(revision)
    if op.git(
        "status",
        "--porcelain",
        "--",
        "scripts/astra/m1_corrected",
        "scripts/astra/m1_corrected2",
        "docs/plans/m1_corrected.md",
        "docs/plans/m1_corrected2.md",
    ):
        raise ValueError("Modified corrected protocol")
    if server_running():
        raise RuntimeError("Another model server is running")
    audit_seeds()
    root = batch(stage)
    op.BASE.mkdir(parents=True, exist_ok=True)
    with (op.BASE / "operator.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        template, arms = prerequisites(stage, revision)
        if any((root / name).exists() for name in ("complete.json", "STOP", "inflight")) or any(
            root.glob("*.partial")
        ):
            raise RuntimeError("Closed, stopped or unresolved request")
        root.mkdir(parents=True, exist_ok=True)
        with op.worker("cuda", root) as (client, props, _):
            current = op.digest(props["chat_template"])
            if template is not None and current != template:
                raise ValueError("Template mismatch")
            meta = metadata(stage, revision, current, arms)
            path = root / "manifest.json"
            if path.exists():
                if json.loads(path.read_text()) != meta:
                    raise ValueError("Changed resume manifest")
            else:
                op.write_once(path, meta)
            cells = plan(stage, arms)
            for c in cells:
                if (root / "STOP").exists():
                    raise RuntimeError("Stop requested")
                if (root / (c["id"] + ".json")).exists():
                    r = op.check_receipt(root, c)
                else:
                    marker = root / "inflight"
                    with marker.open("x") as f:
                        f.write(c["id"])
                    r = op.call(client, c["payload"])
                    op.store(root, c, r)
                    marker.unlink()
                if stage == "smoke" and op.parse(c, r["raw"])[0] != "valid":
                    raise RuntimeError("Invalid smoke retained. Stop for review.")
        records = op.collect(root, cells)
        op.write_once(root / "complete.json", op.digest([meta, records]))


def export(stage, dest):
    revision = op.git("rev-parse", "HEAD")
    template, arms = prerequisites(stage, revision)
    meta, records = verify(stage, revision, template, arms)
    rows, report = evaluate(stage, records, arms)
    dest.mkdir(parents=True, exist_ok=False)
    name = "comprehension.csv" if stage == "comprehension" else "pairs.csv"
    with (dest / name).open("x") as f:
        writer = csv.DictWriter(f, fieldnames=["evidence", *rows[0]], lineterminator="\n")
        writer.writeheader()
        writer.writerows({"evidence": meta["evidence"], **r} for r in rows)
    op.write_once(dest / "summary.json", {"manifest": meta, **report})
    print(
        stage, report.get("arms", list(arms)), "gate passed" if report["passed"] else "gate failed"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("audit", "launch", "export"))
    parser.add_argument("stage", choices=STAGES, nargs="?")
    parser.add_argument("--operator-approved", action="store_true")
    parser.add_argument("--reviewed-revision")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.action == "audit":
        print("Offline only. Distinct responses:", audit_seeds())
        for stage in STAGES:
            cells = plan(stage)
            print(stage, len(cells), op.digest(cells))
    elif not args.stage:
        parser.error("Choose a stage")
    elif args.action == "launch":
        launch(args.stage, args.reviewed_revision, args.operator_approved)
    elif args.out is not None:
        export(args.stage, args.out)
    else:
        parser.error("Export requires a fresh --out directory")


if __name__ == "__main__":
    main()
