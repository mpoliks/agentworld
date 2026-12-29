"""Worlds are grown, split and handed over with scripted minds: nothing is asked and nothing is spent."""

import json
import pickle

import pytest

from scripts.swarm.native import handover, sandbox_run
from scripts.swarm.native import hive_run as hr


class Scripted:
    asked = []  # noqa: RUF012

    def __init__(self, m, *a, **k):
        self.m = m

    def __call__(self, payload):
        self.asked.append((self.m, payload["seed"], payload["messages"][1]["content"]))
        acts = [{"do": "remember", "to": "", "what": "", "units": 0, "text": "I owe Fern 3 clay"}]
        return {"content": json.dumps({"think": "", "acts": acts, "more": False}), "tokens": 200, "cost": 0}


@pytest.fixture
def scripted(tmp_path, monkeypatch):
    monkeypatch.setattr(hr, "OUT", tmp_path)
    for name in ("Room", "Brief"):
        monkeypatch.setattr(sandbox_run, name, Scripted)
    monkeypatch.setattr(sandbox_run, "host", lambda m: None)
    monkeypatch.setattr(Scripted, "asked", [])
    handover.grow(1201, 2, 1)
    return tmp_path


def test_the_ways_differ_only_in_minds_and_notes(scripted):
    grown = json.loads((scripted / "sandbox-grown-1201" / "game.json").read_text())["minds"]
    for way, (more, notes) in handover.WAYS.items():
        Scripted.asked.clear()
        handover.split(1201, way, 1, 1)
        folder = scripted / f"sandbox-grown-1201-{way}-from-3"
        assert sorted(int(f.stem) for f in (folder / "days").iterdir()) == [3, 4], "one day more"
        minds = json.loads((folder / "game.json").read_text())["minds"]
        other = sum(minds[n] != grown[n] for n in grown)
        assert (other > 30) if more else other == 0
        assert sorted(minds.values()) == sorted(grown.values()), "the same mix of models"
        assert len(Scripted.asked) == 50 and all(("I owe Fern" in page) == notes for _, _, page in Scripted.asked)
        a, b = (pickle.loads((scripted / f / "days" / "3.pkl").read_bytes()) for f in ("sandbox-grown-1201", folder.name))
        assert all((p.at, p.has) == (b.people[n].at, b.people[n].has) for n, p in a.people.items()) and a.rng.getstate() == b.rng.getstate()


def test_a_world_that_was_not_grown_cannot_be_split(scripted):
    with pytest.raises(SystemExit):
        handover.split(1202, "both", 1, 1)
