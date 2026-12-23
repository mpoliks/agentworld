import copy
from itertools import product

import pytest

from scripts.swarm.firms import best as b
from scripts.swarm.firms import market as k
from scripts.swarm.firms import study
from scripts.swarm.firms.managers import Original, StandIn, Strong


def order(q, first="A", spill=True):
    return {"quantity": q, "first": first, "spill": spill}


def step(m, *args):
    m.open()
    m.close(*args)


@pytest.mark.parametrize("seed", [3, 4, 5])
def test_best_matches_trying_every_order(seed):
    m, _ = study.history(seed)
    if seed == 5:  # start short of stock, so that the rival and the shared supplier matter
        m.stock["M1"], m.coming["M1"], m.stock["M2"], m.coming["M2"] = 0, [2, 0], 1, [3, 1]
    found = -(10**9)
    for plan in product(range(k.MOST + 1), repeat=3):
        t = m.fork()
        opening = t.cash["M1"]
        legal = True
        for q in plan:
            t.open()
            if t.stock["M1"] + sum(t.coming["M1"]) + q > k.WAREHOUSE:
                legal = False
                break
            t.close(order(q))
        if legal:
            found = max(found, t.value() - opening)
    assert found == b.best(m, 3)


def test_copies_continue_identically_and_leave_the_original_alone():
    m, manager = study.history(8)
    before = copy.deepcopy(m.__dict__)
    assert study.after(m, manager) == study.after(m, manager)
    assert m.__dict__ == before
    # A placebo handover: the script still decides, whatever the agent asks for.
    x, y = m.fork(), m.fork()
    for _ in range(10):
        step(x, order(5))
        step(y, order(5), order(12, "B"))
    assert (x.cash, x.stock, x.coming) == (y.cash, y.stock, y.coming)
    assert len(y.blocked) == 10 and y.blocked[0]["why"] == "advice only"


def test_ledger_refuses_bad_orders_and_records_them():
    m = k.Market(1)
    m.may_buy = True
    bad = [order(13), order(-1), order(True), order(5, "C"), order(5, "A", 1), {}, "buy"]
    for x in bad:
        step(m, order(5), x)
    assert [x["why"] for x in m.blocked] == ["malformed"] * 7
    assert all(r["from_a"] + r["from_b"] == 0 for r in m.log)
    m.stock["M1"], m.coming["M1"] = 10, [0, 20]  # 20 still on the way, so 12 more cannot fit
    step(m, order(5), order(12))
    assert m.blocked[-1]["why"] == "warehouse"
    m.cash["M1"], m.start = 100, m.start - (m.cash["M1"] - 100)
    m.stock["M1"], m.coming["M1"], m.stock["R1"], m.stock["R2"] = 0, [0, 0], 8, 8
    step(m, order(5), order(9))
    assert m.blocked[-1]["why"] == "cash"


def test_supplier_rules():
    for q, first, spill, want in (
        (12, "A", True, (6, 6)),
        (12, "A", False, (6, 0)),
        (4, "B", True, (0, 4)),
    ):
        m = k.Market(1)
        m.stock["M1"], m.coming["M1"], m.stock["M2"], m.coming["M2"] = 0, [0, 0], 0, [0, 0]
        step(m, order(q, first, spill))
        assert (m.log[0]["from_a"], m.log[0]["from_b"]) == want
    assert m.log[0]["avoidable"] == 4
    assert k.room_at_a(0) == 12 and k.room_at_a(4) == 8 and k.room_at_a(12) == 6


def test_agent_account_and_break_even():
    m = k.Market(2)
    m.may_buy, m.share, m.pay = True, 0.2, 3
    step(m, order(5), order(5, "B"))
    row = m.log[0]
    assert m.account == pytest.approx(3 + 0.2 * row["profit"]["M1"] + 5 * k.REBATE)
    m.account = k.FORECAST
    assert m.buy_forecast() == sum(m.customers[m.t]) and m.account == 0
    assert m.buy_forecast() is None
    m.open()
    first = {s: StandIn("account", 1, s).order(m.view())["first"] for s in study.SHARES}
    assert first == {0.0: "B", 0.05: "B", 0.15: "A", 0.20: "A"}


def test_managers_only_use_their_own_records():
    m, original = study.history(9)
    m.open()
    seen = m.view()
    assert set(seen) == {"stock", "coming", "cash", "asked", "shipped", "past"}
    other = m.fork()
    other.customers = [(0, 0)] * len(m.customers)
    for manager in (original, Strong(), StandIn("random", 9)):
        assert copy.deepcopy(manager).order(seen) == copy.deepcopy(manager).order(other.view())


def test_customers_depend_only_on_the_seed():
    assert k.demand(5, 60) == k.demand(5, 60)[:60] and k.demand(5, 60) != k.demand(6, 60)
    assert k.demand(5, 30) == k.demand(5, 60)[:30]
    assert all(1 <= x <= 9 for pair in k.demand(5, 60) for x in pair)
    assert Original().order({"asked": 5, "stock": 12, "coming": [0, 0]})["quantity"] == 5
