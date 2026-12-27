import pytest

from scripts.astra.buyer_welfare import IDS, RESERVED, SEEDS, contrast, ranking, sample
from scripts.swarm.orders import game, page, players


def test_fresh():
    assert not RESERVED.union(SEEDS).intersection(IDS)
    assert len(IDS) == 1200 and len(set(SEEDS)) == 200


def test_ledgers_and_reset():
    before = (game.HEAD, page.HEAD, players.HEAD)
    normal = sample(SEEDS[:12])
    silent = sample(SEEDS[:12], silent=True)
    assert before == (game.HEAD, page.HEAD, players.HEAD)
    assert any(r["jobs"]["failed_cost"] > 0 for r in normal)
    for a, b in zip(normal, silent, strict=True):
        assert a["orders"] == b["orders"]
        for r in b.values():
            assert r["failed_cost"] == 0
        for r in a.values():
            assert r["joint"] == pytest.approx(r["buyer"] + r["incumbent"] + r["others"])
            assert r["pay"] == pytest.approx(
                r["incumbent"] + r["others"] - r["outside"] - r["effort"] - r["helper_talk"]
            )


def test_control_corner():
    sample_rows = sample(SEEDS[:24], head=25)
    assert ranking(sample_rows)[0] == {"buyer": "orders", "joint": "orders"}
    zero = contrast(sample_rows, "orders")
    assert zero["metrics"]["joint"]["sd"] == 0
    assert zero["unanimous"] == 0 and not zero["conflict"]


def test_deviation_profiles():
    from scripts.astra.counteroffer import assess, panels

    rows = panels(SEEDS[:4])
    assert len(rows) == 24
    for silent, mask in ((True, "000"), (False, "111")):
        original = sample(SEEDS[:4], silent=silent)
        for style in ("orders", "one", "jobs"):
            assert rows[style, mask] == [r[style] for r in original]
    for r in assess(rows):
        assert len(r["deviations"]) == 5
        if r["strategy"] == "orders":
            assert all(
                x["sd"] == 0 for k, x in r["deviations"].items() if not k.startswith("buyer")
            )
