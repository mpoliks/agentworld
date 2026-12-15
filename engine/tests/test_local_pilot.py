"""The pilot's experimental controls run without downloads or a GPU."""

import hashlib
import json
from dataclasses import asdict

import pytest

from engine.validation.adversarial import _RunSpec
from scripts import open_models
from scripts.model_panel import score, trials
from scripts.paired_pilot import POINT, SETTINGS, configs, run_pair, summarize

POINT_DATA = json.loads(POINT.read_text())["best_point"]
SPEC = _RunSpec(n_steps=3, n_human_prototypes=60, n_agent_prototypes=600, pairs_per_step=1500)


@pytest.mark.parametrize("setting", SETTINGS)
def test_experimental_arms_match(setting):
    arms = configs(POINT_DATA, 12, setting, SPEC)
    for cfg in arms.values():
        assert cfg.population.seed == 19 and cfg.seed == 12
        assert cfg.rng_split_mode == "per_component"
        assert cfg.population.network_model == ("sbm" if setting == "networked" else "well_mixed")
        assert cfg.n_steps == 3 and cfg.pairs_per_step == 1500
        assert cfg.population.n_agent_prototypes == 600
        assert cfg.population.n_human_prototypes == 60
    on = asdict(arms["productive"])
    assert on["topology"]["base_variance_absorption"] > 0
    on["topology"]["base_variance_absorption"] = 0
    assert on == asdict(arms["disabled"])


def test_trajectory_checkpoints_and_determinism():
    jobs = [(POINT_DATA, 12, setting, SPEC, (1, 3)) for setting in SETTINGS]
    rows = [run_pair(job) for job in jobs]
    assert run_pair(jobs[1]) == rows[1]
    summary = summarize(rows, (1, 3))
    assert len(summary) == 4
    for entry in summary:
        assert entry["n"] == 1
        assert entry["medians"]["reference"]["welfare"] > 0


def test_swapped_controls_and_position_bias():
    medians = {
        "reference": {"welfare": 2, "ebi": 1},
        "productive": {"welfare": 3, "ebi": 10},
        "disabled": {"welfare": 1, "ebi": 20},
    }
    jobs = list(
        trials([{"steps": 200, "n": 4, "setting": s, "medians": medians} for s in SETTINGS])
    )
    assert len(jobs) == 24
    assert all("productive" not in j["prompt"] and "reference" not in j["prompt"] for j in jobs)
    first = score([{**j, "choice": j["order"][0]} for j in jobs])
    assert first["order_sensitive_pairs"] == 12
    assert first["controls_correct_both_orders"] == 0
    consistent = score([{**j, "choice": j["expected"] or "reference"} for j in jobs])
    assert consistent["controls_correct_both_orders"] == 8
    assert consistent["order_sensitive_pairs"] == 0


def test_weights_resume_and_verify(tmp_path, monkeypatch):
    import io

    model = open_models.Model(
        "org/repo", "rev", "tiny.gguf", 4, hashlib.sha256(b"GGUF").hexdigest(), "test"
    )
    monkeypatch.setattr(open_models, "CACHE", tmp_path)
    monkeypatch.setattr(open_models, "RESERVE", 0)
    (tmp_path / "tiny.gguf.part").write_bytes(b"GG")

    def response(request, timeout):
        assert request.get_header("Range") == "bytes=2-3"
        stream = io.BytesIO(b"UF")
        stream.status = 206
        stream.headers = {"Content-Range": "bytes 2-3/4"}
        return stream

    monkeypatch.setattr(open_models, "urlopen", response)
    open_models.download(model)
    assert (tmp_path / "tiny.gguf").read_bytes() == b"GGUF"
    (tmp_path / "tiny.gguf").write_bytes(b"BAD!")
    with pytest.raises(ValueError, match="Checksum"):
        open_models.download(model)
