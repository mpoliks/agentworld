"""M2 operator-only CUDA stages. No server starts during planning or analysis."""

import argparse
import fcntl
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path
from statistics import mean

from scripts.astra.m1 import operator as m1
from scripts.astra.m1.runtime import BUILD, MODEL, call, flags, worker

HERE = Path(__file__).resolve().parent
BASE = m1.ROOT / ".agentworld/m2"
STAGES = {"smoke": 8, "pilot": 1536, "study": 9216}


def node(mode, data=None):
    return subprocess.check_output(
        ["node", str(HERE / "plan.mjs"), mode], text=True, input=data, timeout=240
    )


def plan(stage):
    cells = [json.loads(line) for line in node(stage).splitlines()]
    if (
        len(cells) != STAGES[stage]
        or len({c["id"] for c in cells}) != len(cells)
        or len({c["payload"]["seed"] for c in cells}) != len(cells)
    ):
        raise ValueError("Invalid request set")
    return cells


def vote(raw):
    match = (
        re.fullmatch(r'\s*\{\s*"vote"\s*:\s*"(yes|no)"\s*\}\s*', raw)
        if isinstance(raw, str)
        else None
    )
    return match[1] == "yes" if match else None


def report(stage, records):
    groups = defaultdict(list)
    for key, r in records.items():
        groups["-".join(key.split("-")[2:])].append(vote(r["raw"]))
    cells = {
        k: {"n": len(v), "valid": sum(x is not None for x in v), "yes": v.count(True)}
        for k, v in groups.items()
    }
    out = {
        "cells": cells,
        "eligible": all(g["valid"] >= 0.98 * g["n"] for g in cells.values()),
        "mean_latency_s": mean(r["latency_s"] for r in records.values()),
        "tokens": {
            k: sum(r[k] for r in records.values()) for k in ("prompt_tokens", "completion_tokens")
        },
    }
    if stage == "pilot":
        out["paired_disagreement"] = {}
        for variant in ("order", "wording", "repeat"):
            pairs = [
                (vote(r["raw"]), vote(records[k[:-4] + variant]["raw"]))
                for k, r in records.items()
                if k.endswith("-base")
            ]
            valid = [p for p in pairs if None not in p]
            out["paired_disagreement"][variant] = {
                "valid": len(valid),
                "different": sum(a != b for a, b in valid),
            }
    if stage == "study":
        out["comparison"] = json.loads(
            node("compare", json.dumps([{"id": k, "raw": r["raw"]} for k, r in records.items()]))
        )
    return out


def root(stage):
    return BASE / ("m2-gemma4-cuda-" + stage)


def metadata(stage, revision, cells, template):
    return {
        "stage": stage,
        "revision": revision,
        "plan": m1.digest(cells),
        "template": template,
        "model": MODEL.sha256,
        "build": BUILD,
        "flags": flags("cuda"),
        "evidence": "M2 MODEL VOTES / CUDA / " + stage,
    }


def verify(stage, revision):
    path = root(stage)
    meta = json.loads((path / "manifest.json").read_text())
    cells = plan(stage)
    if meta != metadata(stage, revision, cells, meta["template"]):
        raise ValueError("Protocol mismatch")
    records = m1.collect(path, cells)
    seal = m1.digest([meta, records])
    if seal != json.loads((path / "complete.json").read_text()):
        raise ValueError("Archive mismatch")
    return {**meta, "seal": seal, **report(stage, records)}, records


def launch(stage, revision, approved):
    if not approved:
        raise ValueError("Operator clearance required after M1")
    m1.review(revision)
    if m1.git("status", "--porcelain"):
        raise ValueError("Clean reviewed checkout required")
    path = root(stage)
    path.mkdir(parents=True, exist_ok=True)
    m1.BASE.mkdir(parents=True, exist_ok=True)
    with (m1.BASE / "operator.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if any((path / k).exists() for k in ("complete.json", "STOP")) or any(
            path.glob("*.partial")
        ):
            raise RuntimeError("Closed, stopped or partial batch")
        previous = None
        if stage != "smoke":
            previous, _ = verify("smoke" if stage == "pilot" else "pilot", revision)
            if not previous["eligible"]:
                raise RuntimeError("Validity gate failed")
        cells = plan(stage)
        with worker("cuda", path) as (client, props, _):
            meta = metadata(stage, revision, cells, m1.digest(props["chat_template"]))
            if previous and previous["template"] != meta["template"]:
                raise ValueError("Template changed")
            manifest = path / "manifest.json"
            if not manifest.exists():
                m1.write_once(manifest, meta)
            if json.loads(manifest.read_text()) != meta:
                raise ValueError("Resume mismatch")
            for c in cells:
                if (path / "STOP").exists():
                    raise RuntimeError("Stopped")
                if (path / (c["id"] + ".json")).exists():
                    r = m1.check_receipt(path, c)
                else:
                    r = call(client, c["payload"])
                    m1.store(path, c, r)
                if stage == "smoke" and vote(r["raw"]) is None:
                    raise RuntimeError("Invalid smoke retained")
        m1.write_once(path / "complete.json", m1.digest([meta, m1.collect(path, cells)]))


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=["launch", "export"])
    cli.add_argument("stage", choices=STAGES)
    cli.add_argument("--reviewed-revision", required=True)
    cli.add_argument("--operator-approved-after-m1", action="store_true")
    args = cli.parse_args()
    if args.action == "launch":
        launch(args.stage, args.reviewed_revision, args.operator_approved_after_m1)
    else:
        summary, data = verify(args.stage, args.reviewed_revision)
        dest = m1.ROOT / "outputs/astra/m2/model" / root(args.stage).name
        dest.mkdir(parents=True, exist_ok=False)
        m1.write_once(dest / "summary.json", summary)
        m1.write_once(dest / "votes.json", {k: vote(r["raw"]) for k, r in data.items()})
