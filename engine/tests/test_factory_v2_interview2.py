"""The clarified interview changes one rule sentence and nothing else. No model, no GPU."""

import pytest

from scripts.swarm.factory_v2 import interview as iv
from scripts.swarm.factory_v2 import interview2 as iv2


def test_only_the_game_rules_change():
    old = iv.fixture()
    new = {k: {a: (iv2.clear(s), seen) for a, (s, seen) in v.items()} for k, v in old.items()}
    before, after = ([*x, *y] for x, y in (iv.plan(old), iv.plan(new)))
    assert len(before) == len(after) == 1048
    for a, b in zip(before, after, strict=True):
        assert a["id"] == b["id"]
        if a["part"] in ("gate", "paused"):
            assert b["payload"]["messages"][0]["content"].count(iv2.NEW) == 1
            b["payload"]["messages"][0]["content"] = b["payload"]["messages"][0]["content"].replace(
                iv2.NEW, iv2.OLD
            )
        assert a == b


def test_unexpected_rules_text_is_refused():
    for text in ("no such rule", f"{iv2.OLD} {iv2.OLD}", iv2.NEW):
        with pytest.raises(ValueError, match="rules text"):
            iv2.clear(text)


def test_runner_uses_new_batches_and_text(monkeypatch, tmp_path):
    snaps = iv.fixture()
    monkeypatch.setattr(iv2, "first_snapshots", lambda model, out=None: (snaps, {}))
    for name in ("snapshots", "folder", "SOURCES"):
        monkeypatch.setattr(iv, name, getattr(iv, name))
    iv2.use_clear_rules()
    iv2.use_clear_rules()
    assert iv.folder("gemma4", tmp_path).name == "f8-ask2-gemma4"
    assert iv.SOURCES.count(iv2.SOURCE) == 1
    root, stages = iv.folder("gemma4", tmp_path), iv.plan(iv.snapshots("gemma4")[0])
    assert iv.conduct(root, stages, iv.scripted("size"), log=lambda s: None)
    iv.write_json(root / "manifest.json", iv.design([*stages[0], *stages[1]], {}))
    result = iv.score(iv.structured(iv.load("gemma4", tmp_path)))
    assert result["gate"]["pass"] and result["size_test"]["counts"]


@pytest.mark.parametrize("model", iv.GAMES)
def test_real_saved_games(model):
    if not (iv.OUT / iv.GAMES[model][0]).exists():
        pytest.skip("saved games are only on the GPU machine")
    snaps, _ = iv2.snapshots(model)
    assert all(iv2.NEW in s for people in snaps.values() for s, _ in people.values())
