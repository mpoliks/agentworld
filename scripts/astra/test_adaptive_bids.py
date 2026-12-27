import pytest

from scripts.astra import adaptive_bids as study
from scripts.astra import bid_priors, bid_summary


def test_threshold_and_exploration():
    assert not study.willing(0, 0, 1, 1.2, 0.1)
    assert study.willing(0, 0, 1, 1.2, 0.09)
    assert study.willing(2, 2, 1, 1.2, 0.9)
    assert study.willing(5, 9, 1, 1.2, 0.9)


def test_policies():
    head = study.game.HEAD
    decision = study.willing
    samples = [list(study.path(-1, "main", mode)) for mode in study.variants("main")]
    for rows in samples:
        assert len(rows) == 60
        assert {(r["orders"], r["broadcast"]) for r in rows[:3]} == {(0, 1), (1, 0), (0, 0)}
    assert all(r["eligible"] == r["attempts"] for r in samples[0])
    assert not any(r["attempts"] for r in samples[2])
    for m in ("optimistic", "frozen"):
        assert all(r["broadcast"] for r in bid_priors.path(-1, "fixed", m))
        assert study.willing is decision
        assert study.game.HEAD == head


def test_missing_history(tmp_path):
    (tmp_path / "00.csv").write_text("history,arm,mode,t\n")
    with pytest.raises(ValueError, match="incomplete"):
        bid_summary.read(tmp_path, 0, bid_summary.BASE)


def test_ties():
    stats = bid_summary.estimate([0] * 96)
    assert stats["tied"] == 96
    assert stats["low"] == stats["high"] == 0
