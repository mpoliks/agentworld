"""Cross-check every regular graph on four units against full state ledgers."""

from itertools import combinations, product
from math import exp, log

import pytest

from scripts.astra.authority_claims import SCENARIOS, choices, moments, solve
from scripts.astra.claims_scale import SIZES, closed, scale


def graphs():
    edges = list(combinations(range(4), 2))
    for mask in product((False, True), repeat=6):
        recipients = [{i} for i in range(4)]
        for flag, (u, v) in zip(mask, edges, strict=True):
            if flag:
                recipients[u].add(v)
                recipients[v].add(u)
        if len(set(map(len, recipients))) == 1:
            yield recipients


@pytest.mark.parametrize("p,z,r", product((0.6, 0.95, 0.98, 1.0), (0, 0.5, 1), (0, 2, 4)))
def test_individual_ledger(p, z, r):
    assert len(list(graphs())) == 8
    for g in graphs():
        k = len(g[0])
        book = [[] for _ in g]
        for x in product((0, 1), repeat=4):
            q = 1 - z
            for b in x:
                q *= p if b else 1 - p
            if len(set(x)) == 1:
                q += z * (p if x[0] else 1 - p)
            y = [sum(x[j] / len(g[j]) for j in range(4) if i in g[j]) for i in range(4)]
            assert abs(sum(y) - sum(x)) < 1e-10
            if k == 4:
                assert y == [sum(x) / 4] * 4
            for i, b in enumerate(book):
                b.append((q, y[i], abs(y[i] - x[i])))
        for b in book:
            ce = (
                -log(sum(q * exp(-r * v) for q, v, _ in b)) / r
                if r
                else sum(q * v for q, v, _ in b)
            )
            result = ce, sum(q * (v - p) ** 2 for q, v, _ in b), sum(q * w for q, _, w in b)
            assert result == pytest.approx(moments(p, k, z, r))
            assert result == pytest.approx(closed(p, k, z, r))


def test_equal_states():
    for s in SCENARIOS:
        for p, c, f in product((0.6, 0.98), (0.06, 0.2), (0.06, 0.2)):
            x = solve(p, c, f, s)
            assert x["ce"] <= x["net"] + 1e-9
            assert x["net"] == pytest.approx(x["production"] - x["operating"] - x["finance"])
            assert x["ce"] - x["direct_gain"] >= x["ce"] - x["uninsured_gain"] - 1e-9


def test_controls():
    for size, r, p, j in product(SIZES, (2, 4), (0.6, 0.98), range(51)):
        for scenario in ("flat", "common"):
            assert scale(size, p, j / 200, r, scenario)["direct_gain"] == 0
    assert solve(0.6, 0.2, 0.2)["mode"] == "delegate"
    assert solve(0.6, 0.06, 0.06)["form"] == "degree1"
    assert solve(0.98, 0.06, 0.06)["form"] == "none"
    assert solve(0.6, 0.12, 0.12)["ties"] > 1


def test_same_allocation():
    assert len(list(choices(0.6, 0.02, 0.02))) == 15
    for size in SIZES:
        group = {
            x["form"]: x
            for x in choices(0.6, 0.02, 0.02, flat=True, size=size, law=closed)
            if x["mode"] == "bargain"
        }
        for k in ("variance", "production", "external", "absolute_transfer"):
            assert group["pool"][k] == group["flat"][k] == group[f"degree{size - 1}"][k]
        assert group["flat"]["ce"] - group["pool"]["ce"] == pytest.approx(0.01)


def test_price_range():
    from scripts.astra.claims_boundary import bounds, margin

    for size in SIZES:
        lo, hi = bounds(size)
        if lo is not None:
            assert abs(margin(size, lo)) < 1e-10 and abs(margin(size, hi)) < 1e-10
        for j in range(51):
            f = j / 200
            assert (lo is not None and lo < f < hi) == (margin(size, f) > 1e-10)
            assert margin(size, f, True) <= -0.01 + 1e-10
            assert scale(size, 0.6, f, 2, "base")["direct_gain"] == pytest.approx(
                max(0, margin(size, f)), abs=1e-9
            )
