from fractions import Fraction as Q
from itertools import product

from scripts.astra.finance.study import fee, grid, history, shocks, spare


def test_count_enumeration():
    for c, n in product((2, 4), range(5)):
        total = sum(min(sum(x[4:]), max(0, c - sum(x[:4]))) for x in product((0, 1), repeat=n + 4))
        assert spare(c, n) == Q(total, 2 ** (n + 4))


def test_fees():
    assert fee("recover", 2, (0,) * 4) == 0
    assert fee("private", 2, (0,) * 4) == 0
    for c, b in product([2, 4], [(28,) * 4, (4, 8, 16, 24), (0, 0, 0, 4), (12,) * 4]):

        def revenue(t, c=c, b=b):
            return t * spare(c, sum(x >= t for x in b))

        viable = [t for t in range(4, 29, 4) if revenue(t) >= 4]
        assert fee("private", c, b) == max(viable, key=revenue, default=0)
        assert fee("recover", c, b) == min(viable, default=0)


def test_grid():
    rows = grid()
    assert len(rows) == 384
    for k, c, p, f, policy, base, decision, t, net, delta in rows:
        if policy == "recover":
            assert Q(net) == 0
            assert Q(delta) >= 0
            assert (decision == "none") == (base == "none")
        if decision == "paid":
            assert Q(t) < 1 and Q(net) >= 0
        if k == 8:
            assert decision == base


def test_no_liquidity_constraint():
    d = shocks(0)
    for c in [2, 4]:
        a, r = history(d, c, "private", True, True)
        b, s = history(d, c, "recover", True, True)
        assert a["benefit"] == b["benefit"]
        assert a["fees"] >= b["fees"]
        assert r["early"] == s["early"] and r["late"] == s["late"]
        for x, y in zip(r["days"], s["days"], strict=True):
            assert x[1] == y[1] and x[3:5] == y[3:5]


def test_replay_and_cash():
    for c, pol in product([2, 4], ["private", "closed", "recover"]):
        a, h = history(shocks(3), c, pol, False, True)
        assert (a, h) == history(shocks(3), c, pol, False, True)
        assert sum(h["net"]) == a["benefit"]
        for _, group, t, inside, guests, cash in h["days"]:
            assert min(cash) >= 0 and len(inside + guests) <= c
            assert set(group).isdisjoint(guests)
            assert not guests or t > 0


def test_mobility():
    from scripts.astra.finance.mobility import retention

    alternating = {
        "days": [[d, list(range(4)) if d % 2 else list(range(4, 8))] for d in range(100)]
    }
    assert retention(alternating, 1) == 0
    assert retention(alternating, 20) == 1
