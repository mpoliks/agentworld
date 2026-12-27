from collections import Counter

import pytest

from scripts.astra import venue_learning as study
from scripts.astra.venue_summary import group


def test_partition():
    for seed in range(50):
        assert study.bucket("pooled", "jobs", seed) == study.bucket("pooled", "one", seed)
        assert study.bucket("separate", "jobs", seed) != study.bucket("separate", "one", seed)
        assert study.bucket("random", "jobs", seed) == study.bucket("random", "one", seed)
    assert {study.bucket("random", "jobs", i) for i in range(50)} == {0, 1}
    with pytest.raises(ValueError):
        study.bucket("unknown", "one", 0)


def test_separate_matches_two_standalone_memories(monkeypatch):
    monkeypatch.setattr(study, "T", 6)
    original = study.game.Game.offer
    rows = list(study.path(-1, "fixed", "separate"))
    assert study.game.Game.offer is original
    assert [r["targeted"] for r in rows] == [0, 1] * 3
    for module in (study.game, study.page, study.players):
        monkeypatch.setattr(module, "HEAD", 10)
    for offset, style in enumerate(("jobs", "one")):
        wins, bids = Counter(), Counter()
        for t in range(offset, 6, 2):
            r = study.base.season(992000 - 6 + t, style, "learn", wins, bids, study.game.DEAR)
            assert r.items() <= rows[t].items()


def test_replay_pooled_against_predecessor(monkeypatch):
    # Use unchanged 60-game index spacing and align the older seed range.
    monkeypatch.setattr(study, "T", 60)
    old = list(study.base.path(99, "fixed", "learn"))
    monkeypatch.setattr(study.base, "strategy", lambda *_: "jobs")
    new = list(study.path(-1, "main", "pooled"))
    for x, y in zip(old, new, strict=True):
        assert all(x[k] == y[k] for k in x if k not in {"history", "arm", "mode"})


def test_zero_bids_retained():
    rows = [{"targeted": i, "broadcast": 1 - i, "orders": 0, "attempts": 0} for i in (1, 0)]
    assert dict(group(rows, "fixed", 1, 2))["targeted"] == rows[:1]
    with pytest.raises(ValueError, match="unbalanced"):
        list(group(rows, "fixed", 1, 1))
