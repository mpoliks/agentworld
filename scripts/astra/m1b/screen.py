"""Worksheet-only check: which setup can work out M1B's payoffs? No decisions are asked.

Rules: docs/plans/m1b_model_check.md. Prompts, parser and accuracy minimum come from study.py
unchanged. Operator approval required.

    python -m scripts.astra.m1b.screen launch smoke --operator-approved
    python -m scripts.astra.m1b.screen launch check --operator-approved
    python -m scripts.astra.m1b.screen status
    python -m scripts.astra.m1b.screen export
    python -m scripts.astra.m1b.screen read outputs/astra/m1b/m1b-model-check
"""

import argparse
import csv
import fcntl
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from random import Random
from statistics import mean, median

from scripts.astra.m1.cases import code
from scripts.astra.m1.economy import PRICES
from scripts.astra.m1.operator import digest, git, store, write_once
from scripts.astra.m1b import operator as op
from scripts.astra.m1b import study
from scripts.local_llama import BUILD, FLAGS, worker
from scripts.open_models import CACHE, MODELS, ROOT
from scripts.open_models import verify as verify_weights

# setup: (model, reasoning, request). Each setup gives the model working space in one way.
SETUPS = {
    "gemma4-reasoning": ("gemma4", True, "worksheet"),
    "qwen4-steps": ("qwen4", False, "steps"),
    "qwen4-reasoning": ("qwen4", True, "worksheet"),
}
BLOCKS = {"smoke": range(173000, 173001), "check": range(173001, 173017)}
SLOTS, CONTEXT = 4, 8192
CAP = {True: 7000, False: 2048}
TIMEOUT = 1800
EXPORT = op.EXPORT / "m1b-model-check"
INPUTS = (
    *op.INPUTS,
    "scripts/astra/m1b/screen.py",
    "docs/plans/m1b_model_check.md",
)


def batch(stage, setup):
    return op.BASE / f"check-{stage}-{setup}"


def flags(reasoning):
    out = [*FLAGS, "--device", "CUDA0"]
    out[out.index("--parallel") + 1] = str(SLOTS)
    out[out.index("--ctx-size") + 1] = str(SLOTS * CONTEXT)
    out[out.index("--reasoning") + 1] = "on" if reasoning else "off"
    return out


def plan(stage, setup):
    """The six primary cells per block, in one random order shared by every setup."""
    _, reasoning, task = SETUPS[setup]
    cells = [c for b in BLOCKS[stage] for c in study.cells(b) if c[2] == "seller" or c[3] == 4]
    Random(code("M1B-model-check", stage)).shuffle(cells)
    out = []
    for cell in cells:
        c = study.request((*cell, task))
        c["setup"] = setup
        c["payload"]["max_tokens"] = CAP[reasoning]
        c["payload"]["chat_template_kwargs"] = {"enable_thinking": reasoning}
        out.append(c)
    return out


def ask(client, payload):
    """M1's call, but keeping the reasoning text and allowing long replies."""
    conn = op.connect(client)
    conn.timeout = TIMEOUT
    start = time.monotonic()
    reply = conn.query("/v1/chat/completions", payload)
    (choice,) = reply["choices"]
    return {
        "raw": choice["message"].get("content"),
        "reasoning": choice["message"].get("reasoning_content"),
        "finish": choice.get("finish_reason"),
        "latency_s": time.monotonic() - start,
        "prompt_tokens": reply["usage"]["prompt_tokens"],
        "completion_tokens": reply["usage"]["completion_tokens"],
        "timings": reply.get("timings", {}),
    }


def sources():
    return {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in INPUTS}


def verify(stage, setup):
    root = batch(stage, setup)
    meta = json.loads((root / "manifest.json").read_text())
    if meta["source_sha256"] != sources():
        raise ValueError(f"{root.name}: code or rules changed since the run")
    records = {c["id"]: op.receipt(root, c) for c in plan(stage, setup)}
    if {p.stem for p in root.glob("*-*.json")} != set(records):
        raise ValueError("Unexpected case files")
    if json.loads((root / "complete.json").read_text()) != op.checksum(meta, records):
        raise ValueError("Archive checksum mismatch")
    return {**meta, "archive_sha256": op.checksum(meta, records)}, records


def smoke_ok(setup):
    """Every smoke reply valid, with reasoning text exactly when it was asked for."""
    _, records = verify("smoke", setup)
    want = SETUPS[setup][1]
    return all(
        study.parse(c, records[c["id"]]["raw"])[0] == "valid"
        and bool((records[c["id"]]["reasoning"] or "").strip()) == want
        for c in plan("smoke", setup)
    )


def run(stage, setup):
    root = batch(stage, setup)
    if (root / "complete.json").exists():
        print(f"{root.name}: already complete", flush=True)
        return
    name, reasoning, _ = SETUPS[setup]
    model, cells = MODELS[name], plan(stage, setup)
    root.mkdir(parents=True, exist_ok=True)
    verify_weights(CACHE / model.filename, model)
    with worker(CACHE / model.filename, root / f"{time.time_ns()}.log", flags(reasoning)) as (
        client,
        template,
    ):
        props = client.query("/props")
        if (props["total_slots"], props["default_generation_settings"]["n_ctx"]) != (
            SLOTS,
            CONTEXT,
        ):
            raise RuntimeError("Unexpected slots or context")
        meta = {
            "stage": stage,
            "setup": setup,
            "evidence": f"M1B MODEL CHECK / cuda / {stage}",
            "requests": len(cells),
            "revision": git("rev-parse", "HEAD"),
            "build": BUILD,
            "flags": flags(reasoning),
            "model": model.filename,
            "model_sha256": model.sha256,
            "template_sha256": digest(template),
            "source_sha256": sources(),
        }
        path = root / "manifest.json"
        if path.exists():
            if json.loads(path.read_text()) != meta:
                raise ValueError("Different resume manifest")
        else:
            write_once(path, meta)
        records, todo, start = {}, [], time.monotonic()
        for c in cells:
            if (root / (c["id"] + ".json")).exists():
                records[c["id"]] = op.receipt(root, c)
            else:
                todo.append(c)

        def one(c):
            if (op.BASE / "STOP").exists():
                raise RuntimeError("Stop requested")
            r = ask(client, c["payload"])
            store(root, c, r)
            return r

        with ThreadPoolExecutor(SLOTS) as pool:
            jobs = {pool.submit(one, c): c for c in todo}
            try:
                for i, job in enumerate(as_completed(jobs), 1):
                    records[jobs[job]["id"]] = job.result()
                    each = (time.monotonic() - start) / i
                    print(f"{root.name} {len(records)}/{len(cells)} {each:.1f}s/sheet", flush=True)
            except BaseException:
                pool.shutdown(cancel_futures=True)
                raise
    write_once(root / "complete.json", op.checksum(meta, records))


def launch(stage, approved, setups=tuple(SETUPS)):
    if not approved:
        raise ValueError("Explicit operator approval required")
    if stage == "check":
        if git("status", "--porcelain", "--", *INPUTS):
            raise ValueError("Commit the rules and code first")
        bad = [s for s in setups if not smoke_ok(s)]
        if bad:
            raise RuntimeError(f"Smoke test not clean: {bad}")
    op.BASE.mkdir(parents=True, exist_ok=True)
    with (op.BASE / "operator.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for setup in setups:
            if op.server_running():
                raise RuntimeError("Another model server is running")
            run(stage, setup)
    print(f"{stage} complete", flush=True)


# --- scoring ----------------------------------------------------------------


def rows(stage, setup):
    _, records = verify(stage, setup)
    out = []
    for c in sorted(plan(stage, setup), key=lambda c: c["id"]):
        r = records[c["id"]]
        row = {"setup": setup, **study.sheet_row(c, r), "finish": r["finish"]}
        out.append(row)
    return out


def right_setup(r):
    """Were the option's normal and outage earnings right before any weighting?"""
    a = "abandon" if r["role"] == "buyer" else "reject"
    real = study.truth(r["price"], r["fee"], r["role"])[a]
    return abs(r[f"{a}_normal"] - real[0]) < 1e-6 and abs(r[f"{a}_outage"] - real[1]) < 1e-6


def score(data):
    """Apply the pilot's accuracy minimum to one setup."""
    cells = {}
    for r in data:
        cells.setdefault(f"{r['role']}-{r['price']}", []).append(r)
    usable = {c: mean(r["usable"] is True for r in v) for c, v in sorted(cells.items())}
    exact = {c: mean(r["exact"] is True for r in v) for c, v in sorted(cells.items())}
    valid = [r for r in data if r["status"] == "valid"]
    share = len(valid) / len(data)
    overall = mean(usable.values())
    group = {g: [exact[f"{g}-{k}"] for k in PRICES] for g in ("buyer", "seller")}
    return {
        "sheets": len(data),
        "valid": share,
        "usable": usable,
        "usable_overall": overall,
        "exact": exact,
        "exact_overall": mean(exact.values()),
        "setup_right": sum(map(right_setup, valid)),
        "median_tokens": median(r["completion_tokens"] for r in data),
        "max_tokens": max(r["completion_tokens"] for r in data),
        "seconds_per_sheet": sum(r["latency_s"] for r in data) / len(data) / SLOTS,
        "pass": share >= study.VALID
        and overall >= study.MIN_USABLE
        and min(usable.values()) >= study.MIN_CELL,
        "meets_exact_rule": all(mean(v) >= 0.75 and min(v) >= 0.5 for v in group.values()),
    }


def report(data):
    out = {s: score([r for r in data if r["setup"] == s]) for s in SETUPS}
    passing = [s for s in SETUPS if out[s]["pass"]]
    return {"setups": out, "passing": passing, "chosen": passing[0] if passing else None}


def export():
    metas = {s: verify("check", s)[0] for s in SETUPS}
    evidence = "M1B MODEL CHECK / cuda / check"
    data = [r for s in SETUPS for r in rows("check", s)]
    EXPORT.mkdir(parents=True)
    op.write_rows(EXPORT / "sheets.csv", data, evidence)
    text = json.dumps({"evidence": evidence, "runs": metas, **report(data)}, indent=2)
    (EXPORT / "summary.json").write_text(text + "\n")


def load(path, evidence):
    text = {"setup", "role", "task", "status", "finish"}
    out = []
    with path.open(newline="") as f:
        for record in csv.DictReader(f):
            if record.pop("evidence") != evidence:
                raise ValueError("Mixed evidence")
            row = {}
            for k, v in record.items():
                if v in ("", "True", "False"):
                    row[k] = {"": None, "True": True, "False": False}[v]
                else:
                    row[k] = v if k in text else float(v)
            for k in ("block", "price", "fee"):
                row[k] = int(row[k])
            out.append(row)
    return out


def read(dest):
    """Recompute the report from the exported rows and compare it with the saved one."""
    saved = json.loads((dest / "summary.json").read_text())
    data = load(dest / "sheets.csv", saved["evidence"])
    for setup in SETUPS:
        got = sorted(study.name([r[k] for k in ("block", "price", "role", "fee", "task")]) for r in data if r["setup"] == setup)  # fmt: skip
        if got != sorted(c["id"] for c in plan("check", setup)):
            raise ValueError("Missing, duplicate or unexpected rows")
    fresh = json.loads(json.dumps(report(data)))
    bad = op.differences(fresh, {k: saved[k] for k in fresh})
    if bad:
        raise ValueError(f"Summary mismatch: {bad[:5]}")
    return fresh


def status():
    for stage in BLOCKS:
        for setup in SETUPS:
            root = batch(stage, setup)
            if root.exists():
                done = len(list(root.glob("*-*.json")))
                state = "complete" if (root / "complete.json").exists() else "in progress"
                print(f"{root.name}: {done}/{len(plan(stage, setup))} {state}")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("action", choices=("launch", "status", "export", "read"))
    parser.add_argument("target", nargs="?")
    parser.add_argument("--operator-approved", action="store_true")
    args = parser.parse_args()
    if args.action == "launch":
        if args.target not in BLOCKS:
            parser.error("choose smoke or check")
        launch(args.target, args.operator_approved)
    elif args.action == "status":
        status()
    elif args.action == "export":
        export()
    else:
        print(json.dumps(read(Path(args.target or EXPORT)), indent=2))


if __name__ == "__main__":
    main()
