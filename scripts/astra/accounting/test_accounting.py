from itertools import product

import numpy as np

from .run import ARMS, choose, offer, ranks, schedules, simulate


def exact(cash, q):
    value = 0.0
    for bits in product([False, True], repeat=6):
        prob = 1.0
        owed = True
        count = 0
        for j in range(3):
            go, fail = bits[2 * j : 2 * j + 2]
            prob *= (0.75 if go else 0.25) * (q if fail else 1 - q)
            if go and owed and count < cash + 1:
                count += 1
                owed = fail
        value += prob * 6 * max(0, count - 1)
    return value


def test_prices():
    for q in (0, 0.01, 0.08, 0.2):
        for cash in range(4):
            expected = 6 * (0.84375 * q * (cash > 0) + 0.421875 * q * q * (cash > 1))
            assert abs(exact(cash, q) - expected) < 1e-10


def test_clubs():
    high = ranks(*offer("full", 2))
    cash = np.full((13, 12), 2)
    funded = np.arange(12)[None, :] < np.arange(13)[:, None]
    pick = choose(funded, cash, high)
    assert np.all(pick[:4] < 3)
    assert np.all((pick[4:] == 4) == funded[4:])
    for arm in ("common", "perfect", "good_receipt", "local", "free"):
        for i in range(6):
            assert (choose(funded, cash, ranks(*offer(arm, i))) < 3).all()


def test_scalar():
    pairs, u = schedules([922000])
    for arm in ARMS:
        b = [2] * 24
        for t, stats, bal, _ in simulate(arm, pairs, u):
            price, q, avail = offer(arm, t // 40)
            loans = [
                (i, x, y)
                for i, (x, y) in enumerate(zip(pairs[0, t, :12], pairs[0, t, 12:], strict=True))
                if b[x]
            ]
            while True:
                choices = []
                for _, _, y in loans:

                    def cost(k, y=y, price=price, q=q, b=b):
                        return price[k] + 6 * (
                            0.84375 * q[k] * (b[y] > 0) + 0.421875 * q[k] ** 2 * (b[y] > 1)
                        )

                    choices.append(min(np.where(avail)[0], key=cost))
                failures = [
                    k for k in (3, 4) if avail[k] and choices.count(k) < (6 if k == 3 else 4)
                ]
                if not failures:
                    break
                avail[failures[-1 if arm == "reverse" else 0]] = False
            assert np.isclose(sum(price[k] for k in choices), stats["cost"][0])
            for (i, x, y), k in zip(loans, choices, strict=True):
                b[x] -= 1
                b[y] += 1
                for j in (0, 2, 4):
                    if b[y] and u[0, t, j, i] < 0.75:
                        b[x] += 1
                        b[y] -= 1
                        if u[0, t, j + 1, i] >= q[k]:
                            break
            assert b == bal[0].tolist()
