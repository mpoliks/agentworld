import json

from scripts.astra.homes_screen import CASES, MODELS, ROLES, Screen, check, payload, report, target


def test_engine():
    check()
    for i, (_, d, a, b, _, _) in enumerate(CASES):
        t = target("seller", i)
        assert t["seller_amber_after"] + t["buyer_amber_after"] == 100 * a
        assert t["seller_blue_after"] + t["buyer_blue_after"] == 100 * b
        assert t["freight_paid"] == 10 * d * t["settles"]
        assert t["better_for_me"] == (
            t["seller_amber_after"] + 2 * t["seller_blue_after"] > 100 * a
        )
        assert target("buyer", i)["better_for_me"] == (
            2 * t["buyer_amber_after"] + t["buyer_blue_after"] + t["buyer_dun_after"]
            > 100 * b + 100
        )


def test_threshold():
    rows = {
        (r, i): {"content": json.dumps(target(r, i)), "finish": "stop", "cost": 0}
        for r in ROLES
        for i in range(12)
    }
    assert report(rows)["pass"]
    rows["seller", 0]["content"] = ""
    assert not report(rows)["pass"]
    assert report(rows)["seller"]["correct"] == 11


def test_routes(tmp_path):
    for name, h in MODELS.items():
        b = Screen(name, None, tmp_path, host=h).body(payload("seller", 0))
        assert not b["provider"]["allow_fallbacks"] and b["provider"]["only"] == [h.endpoint]
        assert b["max_tokens"] == 3072 and "seed" not in b
