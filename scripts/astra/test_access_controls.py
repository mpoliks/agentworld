import pytest

from scripts.astra.access_controls import agreement, calibration, diagnostic, menus


def test_controls():
    assert len({m[-1] for m in menus()}) == 12
    assert diagnostic(lambda p, f, o: f)["equal_previous"] == 2
    assert diagnostic(lambda p, f, o: p)["equal_previous"] == 4
    assert diagnostic(lambda p, f, o: "decline")["declined"] == 12
    assert diagnostic(lambda p, f, o: max(o, key=o.get))["higher"] == 8
    assert diagnostic(lambda p, f, o: "A")["previous"] == 6


def test_calibration():
    assert len({q for q, k in calibration()}) == 4
    assert len({tuple(k.values()) for q, k in calibration()}) == 4


def test_blinded():
    rows = [
        {
            "revision": "r",
            "world": w,
            "window": "1",
            "rule_id": "a",
            "reader": n,
            "classification": "supplied",
        }
        for n in "XY"
        for w in "12"
    ]
    rows[0]["classification"] = "recognized"
    assert agreement(rows)[1:] == (0.5, 0, 1)
    for bad in (rows[:-1], rows + rows):
        with pytest.raises(ValueError):
            agreement(bad)
    rows[0]["classification"] = "diffused"
    with pytest.raises(ValueError):
        agreement(rows)
