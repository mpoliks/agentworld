import json

import pytest

from scripts.astra.m1.score import fixture
from scripts.swarm import ability


@pytest.fixture(scope="module")
def cells():
    return ability.plan()


def reply(c, good):
    """Best answers when `good`; otherwise the habits seen so far: always buy, always sell, say 3."""
    if c["part"] == "rules":
        raw = json.dumps({"answer": c["right"] if good else c["right"] + 2})
    elif good or c["task"] == "check":
        raw = fixture(c, "perfect" if good else "arithmetic")
    else:
        habit = "acquire" if c["role"] == "buyer" else "accept"
        raw = json.dumps({"choice": next(k for k, a in c["labels"].items() if a == habit)})
    return {"raw": raw, "reasoning": "x" * (c["mode"] == "on"), "finish": "stop", "completion_tokens": 9}


def test_modes_differ_only_in_reasoning_and_room_for_it(cells):
    smoke, rest = cells
    assert len(smoke) == 8 and len(rest) == 2 * (64 + 24 * 3 * 2 * 2)
    by = {c["id"]: c["payload"] for c in rest}
    assert len(by) == len(rest) and [c["mode"] for c in rest] == ["off"] * 352 + ["on"] * 352
    for i, off in by.items():
        if i.endswith("-off"):
            on = by[i[:-3] + "on"]
            changed = {k for k in on if on[k] != off[k]}
            assert changed == {"max_tokens", "chat_template_kwargs"}


def test_score_tells_better_agents_from_the_same_habits(cells):
    _, rest = cells
    got = {c["id"]: reply(c, c["mode"] == "on") for c in rest}
    out = ability.results(rest, got)
    assert out["on"]["prices_pass"] and out["on"]["rules_pass"]
    assert not out["off"]["prices_pass"] and not out["off"]["rules_pass"]
    assert out["on"]["out_of_time"] == 0
    assert out["on_against_off"] == {"decisions": 144, "better": 48, "worse": 0, "p": pytest.approx(2**-47)}


def test_check_stops_a_model_whose_reasoning_did_not_switch(cells):
    smoke, _ = cells
    got = {c["id"]: reply(c, True) for c in smoke}
    assert ability.ready(smoke, got) == []
    got[smoke[1]["id"]]["reasoning"] = ""
    assert len(ability.ready(smoke, got)) == 1


def test_server_leaves_room_to_reason():
    f = ability.flags()
    assert int(f[f.index("--reasoning-budget") + 1]) + 500 <= ability.THINK_TOKENS
    assert f[f.index("--reasoning") + 1] == "auto"
    assert int(f[f.index("--ctx-size") + 1]) / int(f[f.index("--parallel") + 1]) == 8192
