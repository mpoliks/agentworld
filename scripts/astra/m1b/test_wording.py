"""Scripted checks for the wording comparison. No server or saved replies."""

import json
import re
from contextlib import contextmanager

import pytest

from scripts.astra.m1b import operator as op
from scripts.astra.m1b import study, wording


def reply(c, understands):
    _, k, role, fee, _ = c["key"]
    if c["kind"] == "question":
        real = k - 1 if role == "seller" else 8 - k
        body = {"maker": "plant_A" if understands else "not_stated", "per_order": real if understands else 99}  # fmt: skip
    else:
        sheet = {a: list(v) for a, v in study.truth(k, fee, role).items()}
        if not understands:
            sheet = {a: [70, 0, 49] if a in ("reject", "abandon") else v for a, v in sheet.items()}
        body = {"work": "steps", **sheet}
    return json.dumps(body)


@pytest.fixture
def rig(tmp_path, monkeypatch):
    by_seed = {c["payload"]["seed"]: c for b in (wording.SMOKE, wording.BLOCKS) for c in wording.plan(b)}  # fmt: skip

    def use(rule):
        def ask(client, payload):
            c = by_seed[payload["seed"]]
            assert payload == c["payload"]
            return {
                "raw": reply(c, rule(client, c)),
                "reasoning": None,
                "finish": "stop",
                "latency_s": 1.0,
                "prompt_tokens": 400,
                "completion_tokens": 500,
            }

        @contextmanager
        def fake(weights, log, flags):
            yield weights.name, "template"

        monkeypatch.setattr(wording, "worker", fake)
        monkeypatch.setattr(wording.screen, "ask", ask)

    monkeypatch.setattr(op, "BASE", tmp_path)
    monkeypatch.setattr(wording, "EXPORT", tmp_path / "out")
    monkeypatch.setattr(wording, "git", lambda *a: "")
    monkeypatch.setattr(wording, "verify_weights", lambda *a: None)
    monkeypatch.setattr(op, "server_running", lambda: False)
    return use


def outcome(rig, rule):
    rig(rule)
    wording.launch(True)
    wording.export()
    return wording.read(wording.EXPORT)


def test_plan_is_paired_and_fresh():
    cells = wording.plan(wording.BLOCKS)
    assert len(cells) == 16 * 6 * 2 * 2
    everything = [*wording.plan(wording.SMOKE), *cells]
    assert len({c["payload"]["seed"] for c in everything}) == len(everything)
    used = {*study.BLOCKS["pilot"], *study.blocks("study", 192), *range(173000, 173017)}
    assert not used & {*wording.SMOKE, *wording.BLOCKS}


def test_old_wording_is_the_pilot_prompt():
    key = (174001, 3, "seller", 6)
    old = wording.request(key, "old", "steps")["payload"]["messages"]
    assert old == study.request((*key, "steps"))["payload"]["messages"]
    assert not re.search(r"plant A makes", old[1]["content"], re.IGNORECASE)


def test_new_wording_says_who_earns_what_without_the_answers():
    for role, fee in (("seller", 6), ("buyer", 4)):
        for k in wording.PRICES:
            for kind in ("steps", "question"):
                old, new = (wording.request((174001, k, role, fee), w, kind) for w in wording.WORDINGS)  # fmt: skip
                a, b = (c["payload"]["messages"][1]["content"] for c in (old, new))
                assert "Plant A makes the kits for five of the firms" in b and "{" not in b
                assert old["labels"] == new["labels"]
                assert [x.split(":")[0] for x in a.splitlines()[1:]] == [x.split(":")[0] for x in b.splitlines()[1:]]  # fmt: skip
                assert a.splitlines()[-1] == b.splitlines()[-1]
                given = set(re.findall(r"\d+(?:\.\d+)?", b.split("\nFirst work")[0]))
                assert given <= {"12", "4", "1", "30", "8", str(k), str(fee)}


def test_readings(rig):
    result = outcome(rig, lambda model, c: c["wording"] == "new")
    assert result["reading"] == "wording is the main cause of the seller error"
    assert result["models"]["qwen4"]["accuracy"]["new"]["pass"]


def test_no_effect_is_reported_as_such(rig):
    result = outcome(rig, lambda model, c: False)
    assert result["reading"] == "wording is not the main cause of the seller error"


def test_one_model_only_is_mixed(rig):
    result = outcome(rig, lambda model, c: c["wording"] == "new" and "gemma" in model)
    assert result["reading"] == "mixed"
    path = wording.EXPORT / "questions.csv"
    path.write_text("".join(path.read_text().splitlines(keepends=True)[:-1]))
    with pytest.raises(ValueError, match="Missing"):
        wording.read(wording.EXPORT)


def test_question_parser():
    c = wording.request((174001, 3, "seller", 6), "new", "question")
    assert wording.parse(c, '{"maker": "plant_A", "per_order": 2}')[0] == "valid"
    for bad in (None, "{}", '{"maker": "me", "per_order": 2}', '{"maker": "plant_A", "per_order": true}', '{"maker": "plant_A", "per_order": NaN}'):  # fmt: skip
        assert wording.parse(c, bad)[0] == "invalid"
