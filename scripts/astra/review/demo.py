"""Generate a clearly marked, offline training example from scripted decisions."""

import sys
import tempfile
from pathlib import Path

from scripts.astra.m1.analysis import export
from scripts.astra.m1.operator import plan
from scripts.astra.m1.score import fixture

from .report import render

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "fixtures"
        records = {
            c["id"]: {
                "raw": fixture(c, "random"),
                "latency_s": 0,
                "prompt_tokens": 0,
                "completion_tokens": 0,
            }
            for c in plan("study")
        }
        export("study", records, src, {"evidence": "SCRIPTED FIXTURES ONLY", "stage": "study"})
        render(src, Path(sys.argv[1]), "fixture")
