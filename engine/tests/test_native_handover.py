"""Worlds are grown, split and handed over with scripted minds: nothing is asked and nothing is spent."""

import json
import pickle

import pytest

from scripts.swarm.native import handover, sandbox_run
from scripts.swarm.native import hive_run as hr


class Scripted:
    asked, silent = [], []

    def __init__(self, m, *a, **k):
        self.m = m

    def __call__(self, payload):
        self.asked.append((self.m, payload["seed"], payload["messages"][1]["content"]))
        if self.silent and payload["seed"].endswith(self.silent[0]):
            self.silent.pop(0)
            raise RuntimeError("deepseek41: no reply after 3 tries: ['HTTP 429']")
        acts = [{"do": "remember", "to": "", "what": "", "units": 0, "text": "I owe Fern 3 clay"}]
        return {"content": json.dumps({"think": "", "acts": acts, "more": False}), "tokens": 200, "cost": 0}


@pytest.fixture
def scripted(tmp_path, monkeypatch):
    monkeypatch.setattr(hr, "OUT", tmp_path)
    for name in ("Room", "Brief"):
        monkeypatch.setattr(sandbox_run, name, Scripted)
    monkeypatch.setattr(sandbox_run, "host", lambda m: None)
    monkeypatch.setattr(Scripted, "asked", [])
    monkeypatch.setattr(Scripted, "silent", [])
    monkeypatch.setattr(sandbox_run, "WAIT", 0)
    handover.grow(1201, 2, 1)
    return tmp_path


def test_the_ways_differ_only_in_minds_and_notes(scripted):
    grown = json.loads((scripted / "sandbox-grown-1201" / "game.json").read_text())["minds"]
    for way, (new, notes) in handover.WAYS.items():
        Scripted.asked.clear()
        handover.split(1201, way, 3, 1, 1)
        folder = scripted / f"sandbox-grown-1201-{way}-from-3"
        assert sorted(int(f.stem) for f in (folder / "days").iterdir()) == [3, 4], "one day more"
        minds = json.loads((folder / "game.json").read_text())["minds"]
        other = sum(minds[n] != grown[n] for n in grown)
        assert other == (50 if new else 0), "every seat changes its model, or none does"
        assert sorted(minds.values()) == sorted(grown.values()), "the same mix of models"
        assert len(Scripted.asked) == 50 and all(("I owe Fern" in page) == notes for _, _, page in Scripted.asked)
        a, b = (pickle.loads((scripted / f / "days" / "3.pkl").read_bytes()) for f in ("sandbox-grown-1201", folder.name))
        assert all((p.at, p.has) == (b.people[n].at, b.people[n].has) for n, p in a.people.items()) and a.rng.getstate() == b.rng.getstate()


def test_a_world_can_only_be_split_at_a_morning_that_it_reached(scripted):
    for seed, day in ((1202, 3), (1201, 41)):
        with pytest.raises(SystemExit):
            handover.split(seed, "both", day, 1, 1)


def state(folder, day):
    w = pickle.loads((folder / "days" / f"{day}.pkl").read_bytes())
    return {n: (p.at, p.has, p.memory) for n, p in w.people.items()}, w.rng.getstate(), [e for e in w.log if e["kind"] == "look"]


def test_an_answer_that_never_came_changes_nothing(scripted, capsys):
    handover.split(1201, "as-it-was", 3, 2, 1)
    name = next(iter(json.loads((scripted / "sandbox-grown-1201" / "game.json").read_text())["minds"]))
    Scripted.silent[:] = [f":4:1:{name}"] * 3
    (scripted / "sandbox-grown-1201-as-it-was-from-3").rename(scripted / "untroubled")
    handover.split(1201, "as-it-was", 3, 2, 1)
    assert state(scripted / "untroubled", 5) == state(scripted / "sandbox-grown-1201-as-it-was-from-3", 5)
    said = capsys.readouterr().out
    assert said.count("is begun again") == 3 and "DONE: grown-1201-as-it-was-from-3 reached the morning of day 5" in said


def test_a_run_stops_when_an_answer_keeps_failing_and_can_be_taken_up_again(scripted):
    name = next(iter(json.loads((scripted / "sandbox-grown-1201" / "game.json").read_text())["minds"]))
    Scripted.silent[:] = [f":4:1:{name}"] * (handover.AGAIN + 1)
    with pytest.raises(RuntimeError, match="no reply after"):
        handover.split(1201, "both", 3, 2, 1)
    assert not (scripted / "sandbox-grown-1201-both-from-3" / "days" / "5.pkl").exists()
    handover.split(1201, "both", 3, 2, 1)
    assert (scripted / "sandbox-grown-1201-both-from-3" / "days" / "5.pkl").exists()


def test_the_dealing_for_every_world_of_the_plan():
    for seed in range(1201, 1209):
        a, b = handover.seats(seed, False), handover.seats(seed, True)
        assert sorted(a) == sorted(b) and all(x != y for x, y in zip(a, b, strict=True)) and b == handover.seats(seed, True)


def test_more_people_come_in_the_same_mix_and_the_usual_number_is_dealt_as_before():
    usual = [m for m, v in handover.PANEL.items() for _ in range(v[1])]
    assert len(usual) == handover.PEOPLE and sorted(handover.seats(1501, False)) == sorted(usual)
    assert handover.seats(1501, False, 50) == handover.seats(1501, False)
    for new in (False, True):
        many = handover.seats(1601, new, 200)
        assert sorted(many) == sorted(usual * 4)
    assert all(a != b for a, b in zip(handover.seats(1601, False, 200), handover.seats(1601, True, 200), strict=True))
    for n in (0, 60, -50):
        with pytest.raises(SystemExit):
            handover.seats(1601, False, n)


def test_a_large_world_has_a_name_of_its_own_and_goes_on_where_it_stopped(tmp_path, monkeypatch):
    from scripts.swarm.native import anything_run, problems

    played = []
    monkeypatch.setattr(sandbox_run, "play", lambda name, **k: played.append((name, k["people"], len(k["deal"]))))
    monkeypatch.setattr(handover, "ended", lambda *a: None)
    monkeypatch.setattr(problems, "run", lambda code: ("2\n", ""))
    monkeypatch.setattr(anything_run.subprocess, "check_output", lambda *a, **k: "")
    for more in ([], ["--people", "50"], ["--people", "200"], ["--people", "200", "--words", "free"]):
        monkeypatch.setattr("sys.argv", ["x", "--ground", "shared", "--live", "--seed", "1601", "--days", "3", "--cap", "1", "--spend-approved", *more])
        anything_run.main()
    assert played == [("live-shared-1601", 50, 50), ("live-shared-1601", 50, 50), ("live-shared-1601-of-200", 200, 200), ("free-live-shared-1601-of-200", 200, 200)]
