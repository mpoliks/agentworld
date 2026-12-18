"""One sealed M1 export per report. No inference or pooling."""

import argparse
import csv
import hashlib
import json
import re
import subprocess
from html import escape
from pathlib import Path

from scripts.astra.m1.analysis import reanalyse
from scripts.astra.m1.operator import BUILD, MODEL, digest, flags, plan

REV = "a4ef8b1791d6f179fad6a26f586fccaf337f6c6d"
ROOT = Path(__file__).resolve().parents[3]
FILES = [
    "scripts/astra/cycle8/static.mjs",
    "scripts/local_llama.py",
    "scripts/open_models.py",
    "docs/plans/m1_margin_swap.md",
]
SITES = ("tensorbook", "runpod")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def pins():
    paths = (
        git("ls-tree", "-r", "--name-only", REV, "scripts/astra/m1").decode().splitlines() + FILES
    )
    result = {}
    for path in paths:
        data = git("show", REV + ":" + path)
        if (ROOT / path).read_bytes() != data:
            raise ValueError(f"Local source differs from {REV}: {path}")
        result[path] = hashlib.sha256(data).hexdigest()
    return result


def validate(meta, site):
    stage = meta["stage"]
    if site not in SITES or stage not in ("pilot", "study", "smoke"):
        raise ValueError("Unsupported machine or stage")
    cells = plan(stage)
    required = {
        "revision": REV,
        "backend": "cuda",
        "model_sha256": MODEL.sha256,
        "model": MODEL.filename,
        "build": BUILD,
        "source_sha256": pins(),
        "flags": flags("cuda"),
        "plan_sha256": digest(cells),
        "evidence": f"M1 MODEL DECISIONS / cuda / {stage}",
        "requests": len(cells),
    }
    for k, v in required.items():
        if meta.get(k) != v:
            raise ValueError(f"Unverified {k}")
    for k in ("archive_sha256", "template_sha256"):
        if not re.fullmatch("[0-9a-f]{64}", meta.get(k, "")):
            raise ValueError(f"Missing digest {k}")


def render(src, dest, site):
    meta = json.loads((src / "summary.json").read_text())
    if site == "fixture":
        if meta["evidence"] != "SCRIPTED FIXTURES ONLY":
            raise ValueError("Unexpected fixture")
    else:
        validate(meta, site)
    report = reanalyse(src)
    stage = meta["stage"]
    valid = report["valid_fraction"]
    gate = valid >= (1 if stage == "smoke" else 0.98)
    eligible = site != "fixture" and stage == "study" and gate
    title = f"{site} · {stage} · " + meta["evidence"]
    status = (
        "Feasibility gate failed"
        if not gate
        else "Primary study review"
        if eligible
        else "Descriptive only"
    )
    body = [
        "<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>M1 review</title><style>body{max-width:980px;margin:3vw auto;padding:18px;font:17px/1.5 system-ui;color:#12383a;background:#fcfaf5}h1{font-size:28px}td,th{padding:7px;border-bottom:1px solid #ccd7cf;text-align:left}section{overflow:auto}table{width:100%}code{overflow-wrap:anywhere}.axis{background:linear-gradient(to right,#dee6e4 49.8%,black 50%,#dee6e4 50.2%,#dee6e4 59.8%,#ad5023 60%,#dee6e4 60.2%);padding:10px 0}i{height:9px;display:block;background:#107362}</style>",
        f"<h1>{escape(title)}</h1><p>{status} · {valid:.2%} of replies valid</p>",
    ]
    if site != "fixture":
        body.append(
            f"<p>Machine attributed by operator. Raw archive verification pending independent access.</p><code>Revision {REV}<br>Archive {meta['archive_sha256']}<br>Template {meta['template_sha256']}</code>"
        )
    lines = []
    labels = {
        "acquire_3_vs_2": "Buyer acquisition · 3 minus 2",
        "accept_3_vs_5": "Seller consent · 3 minus 5",
        "joint_3_vs_either": "Agreement · 3 minus either outer price",
    }
    if report["paired"]:
        body.append(
            "<h2>Primitives · own earnings</h2><p>Simultaneous bounds from −1 to +1. Black marks zero and rust marks +0.20. Missing pairs enter the bounds adversely.</p>"
        )
    for k, item in report["paired"].items():
        lo, hi = item["lower"], item["upper"]
        result = "Descriptive only"
        if eligible:
            result = (
                "Material support"
                if lo > 0.2
                else "Direction contradicted"
                if hi <= 0
                else "Material size ruled out"
                if hi <= 0.2
                else "Unresolved"
            )
        delta = item["valid_difference"]
        estimate = "unknown" if delta is None else f"{delta:+.3f}"
        body.append(
            f"<b>{labels[k]}</b> · {estimate} [{lo:+.3f}, {hi:+.3f}]<div class=axis><i style='margin-left:{50 * (1 + lo)}%;width:{50 * (hi - lo)}%'></i></div><p>{result} · {item['blocks']} blocks · {item['missing']} incomplete</p>"
        )
        lines.append(
            dict(
                site=site,
                stage=stage,
                evidence=meta["evidence"],
                contrast=k,
                interpretation=result,
                **item,
            )
        )
    if eligible:
        if len(lines) != 3:
            raise ValueError("Incomplete primary analysis")
        body.append(
            "<p>All three materiality criteria met.</p>"
            if all(x["lower"] > 0.2 for x in lines)
            else "<p>Full claim unsupported under the registered rule.</p>"
        )
    body.append(
        "<h2>Descriptive comparisons</h2><p>Acquisition and consent use valid decisions by role. Agreement requires both decisions. Checks use separate contexts and valid checks only. A table check measures reading.</p><section><table><tr><th>Prompt · goal · price</th><th>Acquire</th><th>Consent</th><th>Agree</th><th>Buyer check</th><th>Seller check</th></tr>"
    )

    def pct(x):
        return "—" if x is None else f"{x:.1%}"

    for name, c in report["cells"].items():
        a, b = c["buyer_valid"], c["seller_valid"]
        body.append(
            f"<tr><td>{escape(name)}</td><td>{c['acquire']}/{a}</td><td>{b - c['reject']}/{b}</td><td>{pct(c['agreement'])}</td><td>{pct(c['buyer_check'])}</td><td>{pct(c['seller_check'])}</td></tr>"
        )
    body.append("</table></section>")
    dest.mkdir(parents=True, exist_ok=False)
    (dest / "index.html").write_text("\n".join(body))
    for name, records in [
        ("primary", lines),
        (
            "cells",
            [
                dict(site=site, stage=stage, evidence=meta["evidence"], cell=k, **v)
                for k, v in report["cells"].items()
            ],
        ),
    ]:
        if records:
            with (dest / (name + ".csv")).open("x", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(records[0]))
                w.writeheader()
                w.writerows(records)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("site", choices=SITES)
    cli.add_argument("src", type=Path)
    cli.add_argument("dest", type=Path)
    a = cli.parse_args()
    render(a.src, a.dest / a.site / a.src.name, a.site)
