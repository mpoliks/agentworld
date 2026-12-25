import json

from scripts.astra import held_screen as h


def test_engine_and_coverage():
    h.check()
    for i, (_, _, a, b, g, _, n, _) in enumerate(h.CASES):
        t = h.target("seller", i)
        assert t["seller_free_amber"] + t["seller_held_amber"] + t["buyer_amber"] == a + g * n
        assert t["buyer_blue"] + t["seller_blue"] == b
        assert t["better_for_me"] == (2 * t["seller_blue"] > t["buyer_amber"])
        assert h.target("buyer", i)["better_for_me"] == (
            2 * t["buyer_amber"] + t["buyer_blue"] + t["buyer_dun"] > b + 100
        )


def test_perfect_only():
    rows = {
        (r, i): {"content": json.dumps(h.target(r, i)), "finish": "stop", "cost": 0}
        for r in h.ROLES
        for i in range(12)
    }
    assert h.report(rows)["pass"]
    rows["seller", 0]["finish"] = "length"
    assert not h.report(rows)["pass"]
