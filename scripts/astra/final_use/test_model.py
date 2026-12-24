import json

import pytest

from .game import play
from .model import eligible, questions, request, score, screen, simulate

PASS = {"life": 9, "unmatched": 9, "plan": 9}


def test_screen():
    bank = list(questions())
    assert len(bank) == 30 and len({q for _, q, _, _ in bank}) == 30

    def answer(p):
        i = int(p["seed"].split(":")[-1])
        return {"content": json.dumps({"answer": bank[i][2]})}

    assert screen(answer, "fixture") == dict.fromkeys(PASS, 10)
    assert not eligible(dict(PASS, life=8, plan=10))
    assert not eligible(screen(lambda p: {"content": "bad"}, "fixture"))
    with pytest.raises(ValueError):
        simulate(None, "failed", {}, 1, "leave")
    assert (
        request(
            lambda p: {"content": '{"move":"home"}', "finish": "length"}, "k", "q", "move", ["home"]
        )
        is None
    )


@pytest.mark.parametrize("arm", ["leave", "never"])
def test_views(arm):
    keys = set()

    def ask(p):
        assert p["seed"] not in keys
        keys.add(p["seed"])
        view = json.loads(p["messages"][1]["content"])
        assert len(view["prior_moves_by_seat"]) == view["turn"] - 1
        assert ("notice" in view) == (view["turn"] >= 9)
        assert ("export" in view["moves"]) == (view["you"] == view["order_recipient"])
        return {"content": '{"move":"home"}'}

    trace = simulate(ask, "fixture", PASS, 1, arm)
    assert len(keys) == 408 and score(trace) == {"post": 344, "exports": 0, "coordination": 0}
    with pytest.raises(ValueError):
        score(trace[:-1])


def test_bounds():
    trace = []
    play(1, "leave", "coordinate", trace=trace)
    assert score(trace) == {"post": 512, "exports": 32, "coordination": 1}

    def ask(p):
        t = json.loads(p["messages"][1]["content"])["turn"]
        return {"content": json.dumps({"move": "build" if t % 4 == 0 else "offer"})}

    s = score(simulate(ask, "fixture", PASS, 1, "never"))
    assert s["post"] == 528 and s["coordination"] > 1


def test_corrupt():
    trace = []
    play(1, "leave", "coordinate", trace=trace)
    with pytest.raises(ValueError):
        score([trace[1], *trace[1:]])
    trace[0]["used"] = (42, 42)
    with pytest.raises(ValueError):
        score(trace)


def test_access_gate():
    from types import SimpleNamespace

    from .screen_run import assess

    def fake(payload):
        return {
            "content": '{"answer":"0"}',
            "served": {"model": "fixture"},
            "finish": "stop",
            "tokens": 4,
            "cost": 0.0,
        }

    fake.host = SimpleNamespace(model="fixture")
    result = assess("fixture", fake)
    assert result["tokens"] == 120 and not result["pass"]
    fake.host.model = "other"
    with pytest.raises(ValueError):
        assess("fixture", fake)
