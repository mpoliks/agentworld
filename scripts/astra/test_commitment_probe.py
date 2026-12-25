from scripts.astra.commitment_probe import trial


def test_hold_saves_a_broken_promise_but_goods_spoil():
    for arm in ("plain", "repriced"):
        assert not trial(arm, 1000, 1000, 100, 1)["settled"]
    assert trial("held", 1000, 1000, 100, 1)["delivered"] == 940


def test_seller_baseline_changes_classification():
    r = trial("held", 1000, 500, 100, 1)
    assert r["reported_both"] and not r["inclusive_both"]
    assert r["seller_reported"] > 0 > r["seller_inclusive"]


def test_no_reservation_same_baseline():
    for arm, amount in (("plain", 500), ("repriced", 470)):
        r = trial(arm, 3000, 500, 100, 1)
        assert r["delivered"] == amount
        assert r["seller_reported"] == r["seller_inclusive"]
