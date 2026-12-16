import json

import pytest

from scripts.swarm.factory_v2 import analyze2, export


def _batch(root, name="b", seeds=(1, 2)):
    src = root / name
    src.mkdir(parents=True)
    (src / "plan.json").write_text(json.dumps({"seeds": list(seeds)}))
    (src / "runner.json").write_text("{}")
    for seed in seeds:
        d = src / f"s{seed}"
        (d / "control").mkdir(parents=True)
        (d / "control" / "51.json").write_text("{}")
        summary = {
            "control": {"windows": {"post": {"units_made": seed}}},
            "treat": {"windows": {"post": {"units_made": seed + 3}}},
        }
        (d / "summary.json").write_text(json.dumps(summary))
        (d / "manifest.json").write_text(json.dumps({"seed": seed}))
    return src


def test_export_copies_only_small_files_and_indexes_them(tmp_path):
    runs, out = tmp_path / "runs", tmp_path / "out"
    _batch(runs)
    meta = export.export("b", runs, out)
    assert meta["seeds"] == [1, 2]
    got = sorted(str(p.relative_to(out / "b")) for p in (out / "b").rglob("*") if p.is_file())
    assert got == [
        "index.json", "plan.json",
        "s1/manifest.json", "s1/summary.json", "s2/manifest.json", "s2/summary.json",
    ]  # fmt: skip
    index = json.loads((out / "b" / "index.json").read_text())
    assert index["files"]["s1/summary.json"] == export.sha256(runs / "b" / "s1" / "summary.json")
    assert export.export("b", runs, out) == meta  # idempotent


def test_export_never_overwrites_different_content(tmp_path):
    runs, out = tmp_path / "runs", tmp_path / "out"
    src = _batch(runs)
    export.export("b", runs, out)
    (src / "s1" / "summary.json").write_text("{}")
    with pytest.raises(SystemExit, match="different content"):
        export.export("b", runs, out)


def test_export_refuses_to_write_into_runs(tmp_path):
    _batch(tmp_path)
    with pytest.raises(SystemExit, match="refusing"):
        export.export("b", tmp_path, tmp_path / "b" / "x")


def test_analysis_reads_export_with_named_control(tmp_path):
    runs, out = tmp_path / "runs", tmp_path / "out"
    _batch(runs)
    export.export("b", runs, out)
    text = analyze2.table(analyze2.load("b", out), "post", ["units_made"], "control")
    assert "median Δ   3.00  (+2/-0 of 2)" in text
    with pytest.raises(SystemExit):
        analyze2.table(analyze2.load("b", out), "post", ["units_made"], "missing")
