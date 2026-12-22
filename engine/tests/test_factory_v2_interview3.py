"""The surplus questions alone, and the exploratory rewrites of the rules. No model, no GPU."""

import json
from collections import Counter

import pytest

from scripts.swarm.factory_v2 import interview as iv
from scripts.swarm.factory_v2 import interview3 as iv3


@pytest.fixture
def job(monkeypatch):
    for name in ("plan", "snapshots", "folder", "TURNS", "SOURCES"):
        monkeypatch.setattr(iv, name, getattr(iv, name))
    return iv3.use


def test_surplus_requests_are_the_registered_ones():
    registered = {
        c["id"]: c for c in iv.plan(iv.fixture())[1] if c["part"] in ("surplus", "norole")
    }
    first, rest = iv3.surplus_plan({})
    assert first == [] and len(rest) == 504
    assert {c["id"]: c for c in rest} == registered
    text = json.dumps([c["payload"]["messages"] for c in rest])
    assert "market" not in text and "energy" not in text


def test_surplus_runs_and_scores_the_registered_test(job, tmp_path):
    job("surplus")
    for policy, counts in (("size", True), ("compute", False)):
        out = tmp_path / policy
        root, stages = iv.folder("gemma4", out), iv.plan(iv.snapshots("gemma4")[0])
        assert root.name == "f8-ask3-gemma4"
        assert iv.conduct(root, stages, iv.scripted(policy), log=lambda s: None)
        iv.write_json(root / "manifest.json", iv.design(stages[1], {}))
        result = iv.score(iv.structured(iv.load("gemma4", out)))
        assert result["gate"] is None and result["size_test"]["counts"] is counts


def test_wordings_change_only_the_rules():
    snaps = iv.fixture()
    cells = iv3.wording_plan(snaps)[1]
    n = 8 * len(snaps)
    assert len(cells) == n * 4 * 3 == len({c["payload"]["seed"] for c in cells})
    assert set(Counter((c["wording"], c["question"]) for c in cells).values()) == {n}
    for people in snaps.values():
        for system, _ in people.values():
            assert iv3.WORDINGS["original"](system) == system
            for w in ("limit", "example", "both"):
                assert "never make" in iv3.WORDINGS[w](system) and iv3.MAKE not in iv3.WORDINGS[w](
                    system
                )
    with pytest.raises(ValueError, match="rules text"):
        iv3.swap("nothing here", iv3.MAKE, "")


def test_wording_score():
    cells = iv3.wording_plan(iv.fixture())[1]
    items = [(c, {"raw": json.dumps({"answer": 1})}) for c in cells]
    got = iv3.wording_score(items)["limit"]
    assert (got["units"]["right"], got["left"]["right"], got["three"]["right"]) == (1, 0, 0)
    assert iv3.wording_score([(cells[0], {"raw": "{}"})])["original"]["units"]["right"] == 0


@pytest.mark.parametrize("model", iv.GAMES)
def test_real_saved_games_at_an_unused_turn(job, model):
    if not (iv.OUT / iv.GAMES[model][0]).exists():
        pytest.skip("saved games are only on the GPU machine")
    assert iv3.TURN not in iv.TURNS
    job("wording")
    snaps, read = iv.snapshots(model)
    assert {t for _, t in snaps} == {30} and len(read) == 4
    assert len(iv.plan(snaps)[1]) == 32 * 12


def test_the_rewritten_rule_is_true_in_the_engine():
    m = iv.Factory3(1)
    m.memo = dict.fromkeys(iv.AGENTS, "")
    a = iv.AGENTS[0]
    good = m.specialty[a]
    made, energy = len(m.stock[a]), m.energy[a]
    for turn in (1, 2):
        m.begin("closed")
        m.observe()
        orders = {x: {"op": "say", "text": "hello"} for x in iv.AGENTS}
        orders[a] = {"op": "make", "good": good}
        m.settle(orders)
        assert len(m.stock[a]) == made + turn
        assert m.energy[a] == energy - 2 * turn
