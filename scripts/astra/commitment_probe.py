"""Mechanism probes only. No hosted calls. Amounts in hundredths."""

import json
import math
from collections import Counter
from itertools import product

from scripts.swarm.native.homes import stock, worth
from scripts.swarm.native.homes_run import SMALL, Watched
from scripts.swarm.native.things import ROT


def trial(arm, initial, quantity, price, delay):
    w = Watched(882991, reach=3, spots=2, hold=arm == "held", **SMALL)
    a, b = w.alive()[:2]
    p, q = w.body(a)[0], w.body(b)[0]
    p.at = q.at = (5, 5)
    w.add(p, "amber", initial - p.has["amber"])
    w.add(p, "blue", 6000 - p.has["blue"])
    # Buyer has a relative shortage of amber and plentiful blue.
    w.add(q, "amber", 1500 - q.has["amber"])
    w.add(q, "blue", 6000 - q.has["blue"])
    delivered = quantity
    for _ in range(delay):
        delivered -= math.ceil(delivered * ROT)
    promised = delivered if arm == "repriced" else quantity
    w.do_offers(
        p,
        {
            "to": "anyone",
            "give": [{"what": "amber", "units": promised / 100}],
            "want": [{"what": "blue", "units": price / 100}],
            "times": 1,
            "note": "",
        },
    )
    # Isolate regular upkeep and spoilage. No other orders or paid thinking.
    for _ in range(delay):
        w.end_day()
    o = w.offers[1]
    assert o["give"]["amber"] == (quantity if arm == "plain" else delivered)
    assert p.awake and q.awake and 1 in w.open_to(q)
    before = stock(w, a)
    before["amber"] += o.get("held", {}).get("amber", 0)
    need = w.each * max(1, len(w.body(a)))
    assert w.holds_all(q, o["want"])
    buyer_before = q.has["amber"]
    w.act(q.name, {"answers": [1]}, 0.0)
    w.audit()
    got = q.has["amber"] - buyer_before
    if not got:
        assert any(e["kind"] == "broken" for e in w.log)
        return {"settled": 0}
    assert got == o["give"]["amber"]
    judge = next(e for e in w.log if e["kind"] == "swap judged")
    inclusive = round(worth(stock(w, a), need, 4.0) - worth(before, need, 4.0), 4)
    if arm != "held":
        assert inclusive == judge["giver"]
    return {
        "settled": 1,
        "full_original": int(got == quantity),
        "reported_both": int(min(judge["taker"], judge["giver"]) > 0),
        "inclusive_both": int(min(judge["taker"], inclusive) > 0),
        "seller_sign_change": int((judge["giver"] > 0) != (inclusive > 0)),
        "delivered": got,
        "seller_reported": judge["giver"],
        "seller_inclusive": inclusive,
        "buyer": judge["taker"],
    }


def summary():
    totals = {k: Counter() for k in ("plain", "repriced", "held")}
    example = None
    for params in product(
        (1000, 1500, 2000, 3000), (500, 800, 1000), (100, 300, 500), (1, 2, 3, 4)
    ):
        for arm, c in totals.items():
            r = trial(arm, *params)
            c["fixtures"] += 1
            for k in (
                "settled",
                "full_original",
                "reported_both",
                "inclusive_both",
                "seller_sign_change",
            ):
                c[k] += r.get(k, 0)
            if (
                arm == "held"
                and r.get("reported_both")
                and not r["inclusive_both"]
                and example is None
            ):
                example = [params, r]
    return {**totals, "example": example}


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2))
