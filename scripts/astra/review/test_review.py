import json
from datetime import datetime, timezone
from decimal import Decimal

import pytest

from scripts.astra.m1.analysis import export
from scripts.astra.m1.operator import manifest, plan
from scripts.astra.m1.score import fixture

from .prepare import prepare
from .report import REV, pins, render


def test_preflight():
    now = datetime(2026, 12, 18, 16, 0, tzinfo=timezone.utc)
    rate = Decimal(".89")
    out = prepare(rate, Decimal(".10"), Decimal(1), 45, now)
    assert out["candidate"]["stopAt"] == "2026-12-18T16:45:00+00:00"
    assert out["candidate"]["ports"] == []
    assert (
        out["stages"]["study"] == "e559c72e4cb32f2e9ea86f82ecfcec8c808cabcc411ebccb4a6f458eae6aab2c"
    )
    for r, v, m in [("0.90", "1", 20), (".89", ".5", 45), (".89", "1", 46), (".89", "21", 1)]:
        with pytest.raises(ValueError):
            prepare(Decimal(r), Decimal(".10"), Decimal(v), m, now)


@pytest.mark.parametrize(("stage", "policy"), [("study", "perfect"), ("pilot", "missing")])
def test_export(tmp_path, stage, policy):
    src = tmp_path / "mock"
    cells = plan(stage)
    responses = {
        c["id"]: {
            "raw": fixture(c, policy),
            "latency_s": 0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
        }
        for c in cells
    }
    meta = manifest(stage, "cuda", REV, cells, "test")
    meta.update(source_sha256=pins(), archive_sha256="a" * 64)
    export(stage, responses, src, meta)
    dest = tmp_path / "check"
    render(src, dest, "tensorbook")
    page = (dest / "index.html").read_text()
    assert ("All three materiality" in page) == (stage == "study")
    assert ("gate failed" in page) == (stage == "pilot")
    with pytest.raises(FileExistsError):
        render(src, dest, "tensorbook")
    p = src / "summary.json"
    changed = json.loads(p.read_text())
    changed["revision"] = "other"
    p.write_text(json.dumps(changed))
    with pytest.raises(ValueError, match="revision"):
        render(src, dest, "runpod")
