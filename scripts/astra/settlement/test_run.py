from itertools import product

import numpy as np

from .run import ARMS, transact


def test_exact():
    # Three independent Bernoulli opportunities and two independent record writes per attempt.
    x = np.ones((len(ARMS), 1, 1), dtype=int) * 4
    expected = np.zeros(len(ARMS))
    for bits in product([0, 1], repeat=9):
        u = np.array([1.0, 1.0, *bits])[:, None, None]
        prob = np.prod(
            [p if not bit else 1 - p for p, bit in zip([0.75, 0.2, 0.2] * 3, bits, strict=True)]
        )
        _, m = transact(x, x, u)
        expected += prob * m["excess"][:, 0, 0]
    for fault, rule, q in [
        ("borrower", "solo", 0.2),
        ("independent", "consent", 0.04),
        ("shared", "consent", 0.2),
        ("borrower", "receipt", 0),
        ("borrower", "key", 0),
    ]:
        exact = 3 * 0.75**2 * 0.25 * q + 0.75**3 * (q + q**2)
        assert np.isclose(expected[ARMS.index((12, fault, rule))], exact)


def test_conflict():
    x = np.ones((len(ARMS), 1, 1), dtype=int)
    _, m = transact(x, x, np.zeros((11, 1, 1)))
    assert m["unpaid"][ARMS.index((12, "false", "consent"))]
    assert not m["unpaid"][ARMS.index((12, "false", "solo"))]
    assert m["unpaid"][ARMS.index((12, "missing", "receipt"))]
    assert m["excess"][ARMS.index((12, "borrower", "solo"))] == 1


def test_scalar_replay():
    from .run import simulate

    seed = 921000
    actual = simulate([seed])
    rng = np.random.default_rng(seed)
    match = [rng.permutation(24) for _ in range(120)]
    u = rng.random((120, 11, 12))
    for j, (start, fault, rule) in enumerate(ARMS):
        bal = [start] * 24
        unfunded = errors = 0
        for t, order in enumerate(match):
            for i, (lender, borrower) in enumerate(zip(order[:12], order[12:], strict=True)):
                if bal[lender] < 6:
                    unfunded += 1
                    continue
                bal[lender] -= 6
                bal[borrower] += 6
                x = u[t, :, i]
                owed = not (fault in ("missing", "both") and x[0] < 0.1)
                claim = not (fault in ("false", "both") and x[1] < 0.1)
                paid = 0
                for a in range(3):
                    opportunity, ub, ul = x[2 + 3 * a : 5 + 3 * a]
                    if (
                        not owed
                        or bal[borrower] < 6
                        or (rule == "consent" and not claim)
                        or (rule == "key" and paid)
                    ):
                        break
                    if opportunity >= 0.75:
                        continue
                    paid += 1
                    bal[borrower] -= 6
                    bal[lender] += 6
                    owed = (
                        rule != "receipt"
                        and fault in ("borrower", "independent", "shared", "both")
                        and ub < 0.2
                    )
                    if fault == "shared":
                        ul = ub
                    claim = (
                        claim and fault in ("lender", "independent", "shared", "both") and ul < 0.2
                    )
                errors += 6 * abs(paid - 1)
        assert np.isclose(actual["errors"][j, 0], errors * 100 / 1440)
        assert np.isclose(actual["unfunded"][j, 0], unfunded * 100 / 1440)
        assert actual["maximum"][j, 0] == max(bal)
