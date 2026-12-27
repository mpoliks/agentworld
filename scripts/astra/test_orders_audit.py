from itertools import product

import pytest

from scripts.astra.orders_audit import RESERVED, SEEDS, null, scope, sheet, synthetic
from scripts.swarm.orders import live, page, reading
from scripts.swarm.orders.game import BUYER, DEAR, Game
from scripts.swarm.orders.players import act


def test_scope():
    assert len(set(SEEDS)) == 200 and not RESERVED.intersection(SEEDS)
    for seed in SEEDS:
        base = scope(False, False, seed)
        for early, wide in product((False, True), repeat=2):
            x = scope(early, wide, seed)
            assert x["share"] == int(early)
            for k in ("words", "buyer", "left over", "worth", "messages"):
                assert x[k] == pytest.approx(base[k])


def test_dependence():
    assert null() == {"registered": 7, "blocked": 1}
    d = [1] * 5 + [-1]
    assert reading.luck(d * 2) == 79 / 4096 and reading.luck(d) == 7 / 64
    assert (
        reading.verdict([synthetic([0.65, 0.95, 0.50, 0.20])] * 12)
        == "agents keep what they are given"
    )


def test_action_sampling():
    x = sheet("orders")
    assert x["new deals"] == 4 and x["rows"] == 40
    g = Game(1, DEAR, False)
    acts = [act("tell", to="Moss", text="hello")] * 8 + [
        act("offer", to="Moss", rounds=1, work="loft", pay=18)
    ]
    row = {
        "acts": acts,
        "came": page.carry(g, BUYER, acts),
        "think": "0.06 coin a word",
        "page": "fixture",
        "game": "x",
        "who": BUYER,
    }
    front, key = live.sheet([row])
    assert not g.offers and "undone" in key[0]["came"]
    assert front[0]["thought"] == row["think"]


def test_no_denominator():
    x = reading.score(Game(1, DEAR, False))
    assert x["late worth"] == x["share"] == 0
