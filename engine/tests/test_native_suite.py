import json

import pytest

from scripts.swarm.native import suite
from scripts.swarm.native.hive import Hive

hr = suite.hr


class Fake:
    """Stands in for the hosted model; every member digs."""

    seen, fail_at = [], 0

    def __init__(self, model, ledger, folder):
        folder.mkdir(parents=True, exist_ok=True)
        self.file, self.ledger = folder / "replies.jsonl", ledger

    def __call__(self, payload):
        Fake.seen.append(payload)
        if Fake.fail_at and len(Fake.seen) > Fake.fail_at:
            Fake.fail_at = 0
            raise RuntimeError("HTTP 402")
        with self.file.open("a") as f:
            f.write(json.dumps({"reply": {"cost": 0.0}}) + "\n")
        content = (
            {"orders": []}
            if payload["json_schema"] is hr.ORDERS
            else {"work": 1, "marks": ["hello"], "remember": ["a line"]}
        )
        return {"content": json.dumps(content), "tokens": 600}


@pytest.fixture
def world(tmp_path, monkeypatch):
    Fake.seen, Fake.fail_at = [], 0
    monkeypatch.setattr(hr, "OUT", tmp_path / "native")
    monkeypatch.setattr(suite, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(hr.cr, "Talker", Fake)
    monkeypatch.setattr(suite, "DAYS", 2)
    monkeypatch.setattr(suite, "SEEDS", range(2, 4))
    monkeypatch.setattr(suite, "credit", lambda: 50.0)
    monkeypatch.setattr(suite.staff, "home", lambda block: tmp_path / "staff")
    (tmp_path / "results").mkdir()
    return tmp_path


def test_the_whole_suite_runs_goes_on_after_a_stop_and_reports(world, monkeypatch):
    Fake.fail_at = 250
    waits = []
    notes = suite.go(45.0, skip=["staff"], sleep=waits.append)
    assert notes == {
        "repeat": "done",
        "staff": "left out by request",
        "looks": "done",
        "squads": "done",
        "silent": "done",
    }
    assert waits == [60]
    n = len(Fake.seen)
    suite.go(45.0, skip=["staff"], sleep=waits.append)
    assert len(Fake.seen) == n  # nothing is played or paid twice
    text = (world / "results/suite.md").read_text()
    assert text.count("Mean difference") == 4 and "left out by request" in text
    got = json.loads((world / "results/suite.json").read_text())
    assert got["looks"]["p_holm"] >= got["looks"]["p"] and set(got["repeat"]["maps"]) == {"2", "3"}


def test_a_stage_that_does_not_fit_the_money_is_not_started(world, monkeypatch):
    monkeypatch.setattr(suite, "credit", lambda: 6.0)
    notes = suite.go(45.0, skip=["staff"])
    assert "not enough money" in notes["repeat"] and notes["squads"] == "done"
    assert (
        "Mean difference" not in (world / "results/suite.md").read_text()
    )  # nothing to compare with yet


def test_calls_a_day_of_each_kind():
    def count(player):
        Fake.seen.clear()
        w, days = Hive(2), []
        player(
            w,
            lambda p: (
                Fake.seen.append(p)
                or {
                    "content": '{"orders": []}'
                    if p["json_schema"] is hr.ORDERS
                    else '{"work": 1, "marks": ["x"], "remember": ["y"]}',
                    "tokens": 600,
                }
            ),
            1,
            lambda: days.append(1),
            8,
        )
        return len(Fake.seen), w

    assert count(suite.looks)[0] == 3 * suite.LOOKS
    assert (
        len({p["seed"] for p in Fake.seen}) == 3 * suite.LOOKS
        and sum("YOUR ORDERS SO FAR" in p["messages"][1]["content"] for p in Fake.seen) == 33
    )
    assert count(suite.squads)[0] == 18
    n, w = count(suite.silent)
    assert n == 90 and not w.marks and all(len(s.lines) == 2 for s in w.swarms.values())


def test_words_fit_each_kind():
    w = Hive(2)
    assert "one of several minds" in suite.squad_rules(
        w
    ) and "the one mind" not in suite.squad_rules(w)
    assert (
        "leave marks" not in suite.silent_rules(w)
        and '"remember"' not in suite.silent_rules(w)
        and "marks" not in suite.SILENT["properties"]
    )


def test_holm_counts_all_three():
    assert suite.holm({"a": 0.01, "b": 0.04, "c": 0.03}) == pytest.approx(
        {"a": 0.03, "c": 0.06, "b": 0.06}
    )
    assert suite.holm({"a": 0.01}) == pytest.approx({"a": 0.03})
