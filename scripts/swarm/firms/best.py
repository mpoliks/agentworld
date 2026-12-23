"""The most M1 can earn from a saved state, knowing the customers. Written apart from market.py so each checks the other."""

import numpy as np

from scripts.swarm.firms import market as k

BASE = 32  # every state variable is below this


def best(m, periods):
    """Exact, by carrying every reachable state forward with its highest profit so far.

    M1's cash limit is ignored, so with little cash this is an upper bound.
    """
    state = np.array([[m.stock["M1"], *m.coming["M1"], m.stock["M2"], *m.coming["M2"],
                       m.stock["R1"], m.stock["R2"]]], dtype=np.int64)  # fmt: skip
    value = np.zeros(1, dtype=np.int64)
    choices = np.arange(k.MOST + 1)
    for d1, d2 in m.customers[m.t : m.t + periods]:
        x, a1, a2, y, b1, b2, r1, r2 = state.T
        x, y = x + a1, y + b1
        n1, n2 = k.SHELF - np.maximum(r1 - d1, 0), k.SHELF - np.maximum(r2 - d2, 0)
        s11, s22 = np.minimum(x, n1), np.minimum(y, n2)
        s12, s21 = np.minimum(x - s11, n2 - s22), np.minimum(y - s22, n1 - s11)
        x, y = x - s11 - s12, y - s22 - s21
        q2 = np.maximum(0, k.RIVAL_LEVEL - y - b2)
        value = value + (k.WHOLESALE - k.CONVERT) * (s11 + s12) - k.HOLD * x
        room = np.maximum(k.QUOTA, k.CAPACITY - q2)
        q = np.repeat(choices[None], len(x), 0)
        ok = (x + a2)[:, None] + q <= k.WAREHOUSE
        cost = k.PRICE_A * np.minimum(q, room[:, None]) + k.PRICE_B * np.maximum(
            q - room[:, None], 0
        )
        i, j = np.nonzero(ok)
        value = value[i] - cost[i, j]
        r1, r2 = k.SHELF - n1 + s11 + s21, k.SHELF - n2 + s22 + s12
        state = np.stack([x[i], a2[i], j, y[i], b2[i], q2[i], r1[i], r2[i]], 1)
        key = np.zeros(len(state), dtype=np.int64)
        for column in state.T:
            key = key * BASE + column
        order = np.lexsort((-value, key))
        keep = order[np.concatenate(([True], np.diff(key[order]) != 0))]
        state, value = state[keep], value[keep]
    return int((value + k.SALVAGE * state[:, :3].sum(1)).max())
