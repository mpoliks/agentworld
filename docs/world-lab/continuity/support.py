"""C1. Run with NumPy 2.4.4. Only aggregate outputs are retained."""
from itertools import product
import csv

import numpy as np


SEEDS = range(53000, 53256)
TICKS = (64, 512, 4096)
ARMS = ('save', 'overflow', 'full')
DISCOUNTS = (.5, .95, .99)


def shocks():
    # One independent stream per player and two streams for common weather.
    return np.array([[np.random.default_rng([s, j]).integers(
        0, 4, size=max(TICKS), dtype=np.uint8) for j in range(4)] for s in SEEDS])


def steps(b, fee):
    """State is the inventory pair before harvest. Weather index = 2*h0 + h1."""
    states = list(product(range(b+1), repeat=2))
    shape = (3, len(states), 4)
    after = np.zeros(shape, int)
    benefit = np.zeros(shape+(2,), int)
    sent = np.zeros(shape, int)
    for a, i, w in np.ndindex(shape):
        stock = [states[i][k] + 2*h for k, h in enumerate(divmod(w, 2))]
        initial = sum(stock)
        donor = int(stock[0] == 0)
        if a and not stock[1-donor] and stock[donor] >= 2 + fee + (b if a == 1 else 0):
            stock[donor] -= 1 + fee
            stock[1-donor] += 1
            sent[a, i, w] = 1
        use = [int(x > 0) for x in stock]
        carry = [max(x-1, 0) for x in stock]
        spoil = sum(max(x-b, 0) for x in carry)
        saved = tuple(min(x, b) for x in carry)
        assert initial == sum(use) + sum(saved) + spoil + fee*sent[a, i, w]
        after[a, i, w] = states.index(saved)
        benefit[a, i, w] = use
        assert use[donor] == int(initial > 0)
    assert np.array_equal(after[0], after[1])
    return after, benefit, sent


def incentives(tables, rho, discount):
    after, use, sent = tables
    n = after.shape[1]
    weights = np.array([1+rho, 1-rho, 1-rho, 1+rho])/4
    q = []
    for a in range(3):
        transition = np.einsum('ijk,j->ik', np.eye(n)[after[a]], weights)
        daily = np.einsum('ijk,j->ik', use[a], weights)
        values = np.linalg.solve(np.eye(n)-discount*transition, daily)
        assert np.allclose(values[:, 0].reshape(int(n**.5), -1).T,
                           values[:, 1].reshape(int(n**.5), -1))
        q.append(use[a] + discount*values[after[a]])
        assert np.max(abs(np.einsum('ijk,j->ik', q[a], weights)-values)) < 1e-10
    for a in (1, 2):
        delta = (q[a]-q[0])[:, weights > 0]
        if rho < 1 and sent[a][:, weights > 0].any():
            yield round(float(delta.min()), 11)
        else:
            yield 'inactive'


def simulation(tables, weather):
    after, use, sent = tables
    arm = np.arange(3)[:, None]
    state = np.zeros((3, len(SEEDS)), int)
    score = np.zeros(state.shape+(2,), int)
    moves = np.zeros(state.shape, int)
    behind = np.ones_like(score, bool)
    for t, w in enumerate(weather.T, 1):
        idx = (arm, state, w)
        score += use[idx]
        moves += sent[idx]
        state = after[idx]
        if t in TICKS:
            delta = score-score[:1]
            behind &= delta < 0
            assert np.all(delta[1] >= 0)
            for a in (1, 2):
                diffs = delta[a].mean(axis=1)/t
                avg = diffs.mean()
                half = 1.96*diffs.std(ddof=1)/len(SEEDS)**.5
                yield [ARMS[a], t, *[round(float(x), 7) for x in (
                    score[0].mean()/t, avg, avg-half, avg+half, moves[a].mean()/t,
                    (delta[a] < 0).any(axis=1).mean(), behind[a].any(axis=1).mean())]]


def run():
    x, y, switch, common = shocks().transpose(1, 0, 2)
    rows = []
    for b, fee, rho in product((0, 1, 3), (0, 1), (0, .75, 1)):
        tables = steps(b, fee)
        margins = list(zip(*(incentives(tables, rho, d) for d in DISCOUNTS)))
        weather = np.where(switch < rho*4, 3*(common//2), 2*(x//2) + y//2)
        data = list(simulation(tables, weather))
        if rho == 1:
            assert all(row[3] == row[6] == 0 for row in data)
        if b == fee == 0:
            assert data[::2] == [['overflow', *r[1:]] for r in data[1::2]]
        for row in data:
            rows.append([b, fee, rho, *row, *margins[ARMS.index(row[0])-1]])
    return rows


if __name__ == '__main__':
    import sys
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow('B fee rho policy tick solo delta low high moves any_loss same_loss min50 min95 min99'.split())
    writer.writerows(run())
