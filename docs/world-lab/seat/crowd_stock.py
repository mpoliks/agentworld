"""One-day best responses after a fixed collision, equal opening stocks 0..50.

Scripted arithmetic only. Enumerate stock in hundredths and preserve native
rounding order. No regrowth or equipment. The two routes commit to all gather
attempts even if the deposit runs out. Not a comparison to waiting, stopping
early, or optimizing the rest of the history.
"""
from itertools import groupby
from crowd_shift import compare
from crowd_world import setup, run_day, G
from scripts.swarm.native.sandbox import FULL, LIVE, STEP, GATHER


def payoffs(stock):
    # Both deposits would follow this same depletion path in isolation.
    left = [stock]
    for _ in range(10):
        n = left[-1]
        take = min(n, round(FULL * (0.25 + 0.75 * min(1, n / 3000)) * 100 / 100))
        left.append(n - take)
    # First day spent four gathers at the left deposit. On the second
    # day each seat receives each execution priority with probability 1/2.
    stay_cost = LIVE + 3 * GATHER
    move_cost = LIVE + 4 * STEP + 2 * GATHER
    both_stay = (left[4] - left[10]) / 2 - stay_cost
    both_move = (left[0] - left[4]) / 2 - move_cost
    stay = left[4] - left[7] - stay_cost
    move = left[0] - left[2] - move_cost
    return {(0,0):(both_stay,)*2, (0,1):(stay,move),
            (1,0):(move,stay), (1,1):(both_move,)*2}


def advantages(stock):
    p = payoffs(stock)
    return tuple(p[1,b][0] - p[0,b][0] for b in (0,1))


def strict_split(stock):
    against_stay, against_move = advantages(stock)
    return against_stay > 0 > against_move


def harmful_switch(stock):
    p = payoffs(stock)
    return strict_split(stock) and p[1,1][0] < p[0,0][0]


def verify(stock):
    w = setup(58188, False)
    for site in w.sites.values():
        site['left'] = stock
    run_day(w, 'A', lambda label, view: [dict(do='move', to='1,3'), G, G])
    assert compare(w) == payoffs(stock), stock


if __name__ == '__main__':
    tests = {0, 1800, 3000, 5000}
    count = 0
    for yes, group in groupby(range(5001), strict_split):
        group = list(group)
        lo, hi = group[0], group[-1]
        tests.update([lo, hi])
        if yes:
            count += len(group)
            print('strict split, inclusive hundredths', lo, hi)
    print('strict count', count)
    for yes, group in groupby(range(5001), harmful_switch):
        group = list(group)
        lo, hi = group[0], group[-1]
        tests.update([lo, hi])
        if yes:
            print('strict split and joint move worse than staying', lo, hi)
    for s in sorted(tests):
        verify(s)
        print(s, advantages(s))
