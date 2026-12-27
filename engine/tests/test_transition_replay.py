"""A replay shows what was played, and can neither ask nor spend (scripts/swarm/transition/replay.py)."""

import json

import pytest

from engine.tests.test_firms_hosted import serving
from engine.tests.test_transition_live import HOST, act, answer
from engine.tests.test_transition_pair import play
from scripts.swarm.firms import hosted
from scripts.swarm.native import model_screen
from scripts.swarm.transition import live, pair, replay

NAME = "kimi32flash"
ACTS = [act("eat", units=2), act("say", to="Dean", text="How is your field?"), act("offer", give="1 coin", want="0.5 grain", units=3, text="for tonight"), act("take", on=1430, units=1)]


@pytest.fixture
def played(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "secret-key")
    monkeypatch.setattr(live, "OUT", tmp_path)
    monkeypatch.setattr(model_screen, "host", lambda name: HOST)
    monkeypatch.setitem(live.MODELS, NAME, ("a", "b", "none"))
    with serving(answer(ACTS)) as (url, _):
        x = play(tmp_path / "x", url, 2, names=(NAME,), dear=0.25)
    monkeypatch.setattr(hosted.Asker, "send", lambda *a: pytest.fail("a replay asked somebody"))
    monkeypatch.delenv("OPENROUTER_API_KEY")
    return x


def test_a_replay_comes_out_as_it_was_played(played, tmp_path):
    out, minds = replay.play("x", NAME, "words free", 1, 0.25, length=2)
    w, days = played.w, out["days"]
    assert out["whole"] and [d["day"] for d in days] == list(range(1, pair.PAST + 3))
    assert [d["row"]["claims"] for d in days[-2:]] == [round(d["claims"], 2) for d in w.days[-2:]]
    assert [s["came"] for d in days[-2:] for s in d["steps"]] == [r["came"] for r in played.record]
    said = [e for d in days[-2:] for s in d["steps"] for e in s["ev"] if e["kind"] == "said"]
    assert said and len(said) == sum(r["kind"] == "said" for r in w.log)
    assert set(minds) == {41, 42} and len(minds[41]) == 24 and all("day 41" in saw.lower() for saw, _ in minds[41].values())
    evening, morning = days[-2]["steps"][-1]["have"], days[-1]["have"]
    for n, (nation, coin, *_) in evening.items():  # what is shown to be paid at night is all that changes hands
        got = sum(x[2] * ((x[1] == n) - (x[0] == n)) for x in days[-2]["pays"] if x[3] == nation)
        assert morning[n][1] == pytest.approx(coin + got, abs=0.1), n
    json.dumps(out)


def test_a_run_that_is_not_over_is_shown_as_far_as_it_went(played, tmp_path):
    kept = tmp_path / "x" / NAME / "replies.jsonl"
    lines = kept.read_text().splitlines()
    kept.write_text("\n".join(lines[:30]) + "\n" + lines[30][:50])  # the last line is still being written
    out, _ = replay.play("x", NAME, "words free", 1, 0.25, length=2)
    assert not out["whole"] and out["days"][-1]["open"] and out["days"][-1]["day"] == 42 and 0 < len(out["days"][-1]["steps"]) <= 6
    assert kept.read_text().endswith(lines[30][:50])  # and what was kept is left as it is


def test_a_replay_that_comes_out_otherwise_is_refused(played, tmp_path):
    (tmp_path / "x/world.json").write_text(json.dumps({"end": {"Dean": 1.0}}))
    with pytest.raises(AssertionError, match="as it was played"):
        replay.play("x", NAME, "words free", 1, 0.25, length=2)


def test_a_run_can_be_played_again_from_what_was_published(played, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(replay, "RECORDS", tmp_path / "records")
    monkeypatch.setattr(replay, "LOT", 20)
    replay.pack("x", NAME)
    files = sorted((tmp_path / "records" / "x").glob("*"))
    assert [f.name for f in files] == ["00.jsonl.xz", "01.jsonl.xz", "commit.txt", "host.json"]  # forty of forty-eight: it is still being played
    text = replay.answers("x", NAME, records=True)
    assert len(text.splitlines()) == 40 and not any(f'"{k}"' in text for k in replay.PRIVATE)
    ours, _ = replay.play("x", NAME, "words free", 1, 0.25, length=2)
    monkeypatch.setattr(model_screen, "host", lambda name: pytest.fail("whoever checks a record has no need of the network"))
    theirs, _ = replay.play("x", NAME, "words free", 1, 0.25, length=2, records=True)
    assert theirs["days"][:41] == ours["days"][:41] and not theirs["whole"]
    replay.table("x", theirs)
    assert "  41 " in capsys.readouterr().out


def test_answers_that_were_given_in_another_world_say_so(played, tmp_path, monkeypatch):
    monkeypatch.setattr(replay, "RECORDS", tmp_path / "records")
    replay.pack("x", NAME)
    monkeypatch.setitem(live.seats.RULES, "lived known", live.seats.RULES["lived known"] + " More was said.")
    with pytest.raises(SystemExit, match="git checkout [0-9a-f]{40}"):
        replay.play("x", NAME, "words free", 1, 0.25, length=2, records=True)
