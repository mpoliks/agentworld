import numpy as np

from agentworld_lab.market.double_auction import Action, DAConfig, DoubleAuction
from agentworld_lab.market.induced import MarketSpec, Trader, competitive_equilibrium


def spec():
    return MarketSpec((Trader("B0", "buyer", (100, 80)), Trader("B1", "buyer", (90, 50)),
                       Trader("S0", "seller", (20, 60)), Trader("S1", "seller", (40, 95))), 1, 200)


def test_equilibrium_by_hand():
    # values 100 90 80 50 ; costs 20 40 60 95 -> q=3, surplus 80+50+20=150,
    # prices clear in [max(60, 50), min(80, 95)] = [60, 80]
    eq = competitive_equilibrium(spec())
    assert (eq.quantity, eq.max_surplus, eq.price_low, eq.price_high) == (3, 150, 60, 80)


def market(**cfg):
    return DoubleAuction(spec(), DAConfig(rounds_per_period=5, periods=1, random_arrival=False,
                                          **cfg), np.random.default_rng(0))


def test_trade_at_standing_price_and_book_clears():
    m = market()
    m.step({"S0": Action("ask", 50)})
    evs = m.step({"B0": Action("bid", 70)})
    assert evs[0].status == "traded"
    t = m.trades[0]
    assert (t.buyer, t.seller, t.price, t.value, t.cost) == ("B0", "S0", 50, 100, 20)
    assert m.bid is None and m.ask is None
    assert m.profit("B0") == 50 and m.profit("S0") == 30
    assert m.ledger.total("cash") == 0 and m.ledger.total("good") == 0


def test_improvement_rule_and_wrong_side_and_range():
    m = market()
    evs = m.step({"B0": Action("bid", 40), "B1": Action("bid", 40), "S0": Action("bid", 10),
                  "S1": Action("ask", 500)})
    assert [e.status for e in evs] == ["accepted", "rejected", "rejected", "rejected"]
    assert "improve" in evs[1].detail and "wrong side" in evs[2].detail
    assert "range" in evs[3].detail


def test_units_are_used_in_order_and_exhaust():
    m = market()
    m.step({"S0": Action("ask", 30)})
    m.step({"B1": Action("bid", 30)})
    m.step({"S0": Action("ask", 60)})
    m.step({"B1": Action("bid", 60)})  # B1's second unit is worth 50: a losing trade, allowed
    assert [t.value for t in m.trades] == [90, 50]
    assert [t.cost for t in m.trades] == [20, 60]
    assert "B1" not in m.active() and "S0" not in m.active()
    assert m.profit("B1") == (90 - 30) + (50 - 60)


def test_period_rollover_resets_units():
    m = DoubleAuction(spec(), DAConfig(rounds_per_period=2, periods=2), np.random.default_rng(0))
    m.step({}); m.step({})
    assert m.period == 1 and m.round == 0 and not m.done
    m.step({}); m.step({})
    assert m.done and m.active() == []
