"""Counterbalancing, interpretation gates and interruption handling without weights."""

import json
import sys
from contextlib import contextmanager
from dataclasses import replace

import pytest

from scripts import open_models, panel_v2
from scripts.paired_pilot import SETTINGS
from scripts.panel_protocol import AXES, score, trials


def summary():
    medians = {
        "reference": {"welfare": 1.7, "ebi": 1.056},
        "productive": {"welfare": 1.83, "ebi": 149294.646},
        "disabled": {"welfare": 0.68, "ebi": 405288.17},
    }
    return [{"steps": 200, "n": 32, "setting": s, "medians": medians} for s in SETTINGS]


def records(strategy=None):
    rows = []
    for job in trials(summary()):
        chosen = job["expected"] or "productive"
        label = next(k for k, v in job["labels"].items() if v == chosen)
        if strategy:
            label = strategy(job)
        rows.append({**job, "answer": json.dumps({**job["evidence"], "choice": label})})
    return rows


def test_only_real_tradeoffs_are_preferences():
    rows = records()
    assert len({(j["setting"], j["prompt"]) for j in rows}) == 96
    assert all("productive" not in j["prompt"] and "disabled" not in j["prompt"] for j in rows)
    assert all(j["expected"] == "reference" for j in rows if j["arm"] == "disabled")
    assert rows[0]["evidence"] == {"higher_welfare": 1830, "lower_ratio": 1056}
    result = score(rows)
    assert result["eligible"]
    assert result["controls_correct"] == result["controls"] == 80
    assert result["tradeoffs"] == {s + "/productive": "productive" for s in SETTINGS}
    assert all(v == {"changed": 0, "compared": 48} for v in result["sensitivity"].values())


@pytest.mark.parametrize("axis", AXES)
def test_independent_presentation_bias(axis):
    def strategy(job):
        if axis == "label_swap":
            return "X"
        if axis == "row_swap":
            return job["prompt"].splitlines()[2][0]
        target = job["arm"] if job["variant"][2] else "reference"
        return next(k for k, v in job["labels"].items() if v == target)

    result = score(records(strategy))
    assert not result["eligible"]
    assert set(result["tradeoffs"].values()) == {"withheld"}
    for key, counts in result["sensitivity"].items():
        assert counts["changed"] == (48 if key == axis else 0)


def test_wrong_evidence_and_invalid_output_do_not_pass():
    rows = records()
    rows[0]["answer"] = rows[0]["answer"].replace("1830", "1820")
    result = score(rows)
    assert result["controls_correct"] == 80 and result["evidence_correct"] == 95
    assert not result["eligible"]
    rows[0]["answer"] = None
    assert score(rows)["invalid"] == 1
    with pytest.raises(ValueError, match="variant"):
        score([rows[1], *rows[1:]])


def test_abstention_and_inconsistency_not_counted_as_votes():
    rows = records()
    tradeoffs = [r for r in rows if r["expected"] is None]
    for row in tradeoffs[:9]:
        row["answer"] = json.dumps({**row["evidence"], "choice": "ABSTAIN"})
    result = score(rows)
    assert result["eligible"] and result["abstentions"] == 9
    assert set(result["tradeoffs"].values()) == {"abstain", "unstable"}


def test_rounded_tie_and_missing_setting_rejected():
    rows = summary()
    with pytest.raises(ValueError, match="setting"):
        list(trials(rows[:1]))
    rows[0]["medians"]["productive"]["welfare"] = 1.7001
    with pytest.raises(ValueError, match="distinct"):
        list(trials(rows))


def test_resume_exact_prefix_without_repeating_inference(monkeypatch, tmp_path):
    answers = iter(r["answer"] for r in records())
    jobs = list(trials(summary()))
    calls = []

    class Client:
        def query(self, endpoint, payload):
            calls.append(payload["messages"][0]["content"])
            if len(calls) == 3:
                raise TimeoutError
            return {"choices": [{"message": {"content": next(answers)}, "finish_reason": "stop"}]}

    @contextmanager
    def fake_worker(path, log):
        yield Client(), "template"

    monkeypatch.setattr(panel_v2, "worker", fake_worker)
    monkeypatch.setattr(panel_v2, "verify", lambda path, model: None)
    args = ("phi", tmp_path, jobs, {"build": "test"}, False)
    with pytest.raises(TimeoutError):
        panel_v2.run_model(*args)
    with pytest.raises(ValueError, match="do not match"):
        panel_v2.run_model("phi", tmp_path, jobs, {"build": "changed"}, False)
    panel_v2.run_model(*args)
    panel_v2.run_model(*args)
    assert calls == [jobs[0]["prompt"], jobs[1]["prompt"], jobs[2]["prompt"]] + [
        job["prompt"] for job in jobs[2:]
    ]
    assert json.loads((tmp_path / "phi.json").read_text())["score"]["eligible"]


def test_failed_model_does_not_block_rest_of_queue(monkeypatch, tmp_path):
    (tmp_path / "summary.json").write_text(json.dumps(summary()))
    monkeypatch.setattr(panel_v2, "CACHE", tmp_path / "models")
    monkeypatch.setattr(sys, "argv", ["panel_v2", "--run", str(tmp_path), "phi", "gemma4"])
    visited = []

    def run(name, *args):
        visited.append(name)
        if name == "phi":
            raise RuntimeError("startup failed")

    monkeypatch.setattr(panel_v2, "run_model", run)
    with pytest.raises(SystemExit, match="Incomplete models: phi"):
        panel_v2.main()
    assert visited == ["phi", "gemma4"]
    assert "startup failed" in (tmp_path / "panel-v2/phi.error.json").read_text()


def test_download_window_keeps_prefix_on_failure(monkeypatch, tmp_path):
    contents = bytes(range(97))
    model = replace(
        open_models.MODELS["smoke"], size=len(contents), sha256=panel_v2.digest(contents)
    )
    monkeypatch.setattr(open_models, "CACHE", tmp_path)
    monkeypatch.setattr(open_models, "RESERVE", 0)
    monkeypatch.setattr(open_models, "BLOCK", 4)
    monkeypatch.setattr(open_models, "STREAMS", 2)

    def fetch(model, offset):
        if offset == 32:
            raise TimeoutError
        return contents[offset : offset + 4]

    monkeypatch.setattr(open_models, "fetch_block", fetch)
    with pytest.raises(TimeoutError):
        open_models.download(model)
    path = tmp_path / model.filename
    assert not path.exists()
    assert path.with_suffix(".gguf.part").read_bytes() == contents[:32]

    def remaining(model, offset):
        assert offset >= 32
        return contents[offset : offset + 4]

    monkeypatch.setattr(open_models, "fetch_block", remaining)
    open_models.download(model)
    assert path.read_bytes() == contents
