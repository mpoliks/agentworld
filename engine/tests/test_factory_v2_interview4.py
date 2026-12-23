import pytest

from scripts.swarm.factory_v2 import interview as iv
from scripts.swarm.factory_v2 import interview3 as iv3
from scripts.swarm.factory_v2 import interview4 as iv4


def seeds(cells):
    return [(c["id"], c["payload"]["seed"], c["payload"]["messages"][-1]) for c in cells]


def test_only_the_rules_text_changes(monkeypatch):
    for name in ("plan", "folder", "SOURCES"):
        monkeypatch.setattr(iv, name, getattr(iv, name))
    snaps = iv.fixture()
    old_gate, old_rest = iv.plan(snaps)
    iv4.use()
    gate, rest = iv.plan(snaps)
    assert seeds(gate) == seeds(old_gate)
    assert seeds(rest) == seeds([c for c in old_rest if c["part"] == "paused"])
    assert len(gate) == 160 and len(rest) == 384
    for c in (*gate, *rest):
        assert iv3.LIMIT in c["payload"]["messages"][0]["content"]
    assert iv.folder("gemma4").name == "f8-ask4-gemma4"
    assert iv4.SOURCE in iv.SOURCES


def test_chosen_rewrite_is_the_shorter_of_the_two_that_passed():
    system = iv.prompts(iv.Factory3(1))[0]
    length = {w: len(iv3.WORDINGS[w](system)) for w in ("example", "both")}
    assert min(length, key=length.get) == iv4.CHOSEN


def test_a_failed_check_still_stops_the_interview(tmp_path, monkeypatch):
    first, rest = iv4.plan(iv.fixture())
    done = iv.conduct(tmp_path, (first, rest), iv.scripted("misreader"), lambda s: None)
    assert not done and len(list((tmp_path / "answers").iterdir())) == len(first)


@pytest.mark.parametrize("policy", ["careful"])
def test_a_pass_goes_on(tmp_path, policy):
    assert iv.conduct(tmp_path, iv4.plan(iv.fixture()), iv.scripted(policy), lambda s: None)
