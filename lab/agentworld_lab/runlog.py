"""Write runs to disk and export them for the trace inspector.

Layout of one batch (one execution of a card):

    <batch>/batch.json            card, code version, backends, per-run summary
    <batch>/summary.csv           one row of measures per run
    <batch>/<run_id>/manifest.json
    <batch>/<run_id>/{events,trades,ledger,decisions,book}.parquet
    <batch>/<run_id>/calls.jsonl  every model request and response
    <batch>/<run_id>/trace.json   written on export, read by the inspector

The manifest pins what is needed to rerun: card digest, code commit and
dirty flag, engine source digest, prompt template digest, seeds, backend
descriptions (model, weights digest where the server reports one).
"""

from __future__ import annotations

import hashlib
import json
import platform
import subprocess
from dataclasses import asdict
from pathlib import Path

import pandas as pd

import agentworld_lab
from agentworld_lab.agents.model import template_hash
from agentworld_lab.runner import Run, measures

PKG_DIR = Path(agentworld_lab.__file__).parent


def engine_digest() -> str:
    h = hashlib.sha256()
    for p in sorted(PKG_DIR.rglob("*.py")):
        h.update(p.relative_to(PKG_DIR).as_posix().encode())
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


def code_version() -> dict:
    def git(*args):
        try:
            return subprocess.run(["git", *args], check=False, cwd=PKG_DIR, capture_output=True, text=True,
                                  timeout=10).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return ""
    return {"commit": git("rev-parse", "HEAD") or None,
            "dirty": bool(git("status", "--porcelain", "--", str(PKG_DIR.parent))),
            "engine_digest": engine_digest(), "prompt_template_digest": template_hash(),
            "package_version": agentworld_lab.__version__, "python": platform.python_version()}


def _parquet(rows: list[dict], path: Path) -> None:
    pd.DataFrame(rows).to_parquet(path, index=False)


def write_batch(out: Path, runs: list[Run], backends: dict, max_usd: float) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    card = runs[0].card
    version = code_version()
    backend_desc = {n: b.describe() for n, b in backends.items()}
    rows = []
    for r in runs:
        d = out / r.run_id
        d.mkdir(exist_ok=True)
        meas = measures(r)
        manifest = {
            "run_id": r.run_id, "card": card.name, "card_digest": card.digest(),
            "population": r.population.model_dump(mode="json"), "seed": r.seed,
            "status": r.status, "started": r.started, "finished": r.finished,
            "environment": card.environment.model_dump(mode="json"),
            "traders": [asdict(t) for t in r.spec.traders],
            "equilibrium": asdict(r.eq),
            "policies": {tid: p.describe() for tid, p in r.policies.items()},
            "backends": {n: backend_desc[n] for n in backend_desc
                         if any(getattr(p, "backend", None) == n for p in r.policies.values())},
            "code": version, "max_usd": max_usd, "measures": meas,
        }
        (d / "manifest.json").write_text(json.dumps(manifest, indent=1, default=str))
        _parquet(r.market.event_records(), d / "events.parquet")
        _parquet(r.market.trade_records(), d / "trades.parquet")
        _parquet(r.market.ledger.records(), d / "ledger.parquet")
        _parquet(r.decisions, d / "decisions.parquet")
        _parquet(r.market.book_history, d / "book.parquet")
        with (d / "calls.jsonl").open("w") as f:
            for c in r.calls:
                f.write(json.dumps(c, default=str) + "\n")
        rows.append({"run_id": r.run_id, "population": r.population.name, "seed": r.seed,
                     "status": r.status,
                     **{k: v for k, v in meas.items() if k != "per_period"}})
    pd.DataFrame(rows).to_csv(out / "summary.csv", index=False)
    (out / "batch.json").write_text(json.dumps({
        "card": card.model_dump(mode="json"), "card_digest": card.digest(), "code": version,
        "backends": backend_desc, "max_usd": max_usd, "runs": rows}, indent=1, default=str))
    return out


def export_trace(run_dir: Path) -> Path:
    """Bundle one run into a single JSON file for the inspector."""
    run_dir = Path(run_dir)
    manifest = json.loads((run_dir / "manifest.json").read_text())

    def table(name):
        p = run_dir / f"{name}.parquet"
        if not p.exists():
            return []
        return json.loads(pd.read_parquet(p).to_json(orient="records"))

    calls = []
    cp = run_dir / "calls.jsonl"
    if cp.exists():
        calls = [json.loads(line) for line in cp.read_text().splitlines() if line.strip()]
    trace = {"manifest": manifest, "events": table("events"), "trades": table("trades"),
             "ledger": table("ledger"), "decisions": table("decisions"), "book": table("book"),
             "calls": calls}
    path = run_dir / "trace.json"
    path.write_text(json.dumps(trace, default=str))
    return path
