"""Post-publication arithmetic on the six counts per arm at ac89b5f."""
from collections import Counter
from fractions import Fraction
from math import comb

OWN = (5, 10, 5, 10, 8, 9)
SUCCESSOR = (7, 10, 5, 10, 5, 9)
ABSENT = (0,) * 6


def combine(left, right):
    result = Counter()
    for x, a in left.items():
        for y, b in right.items():
            result[x + y] += a * b
    return result


def weight(x, sign):
    return {sign*k: comb(10, k)*x**k*(10-x)**(10-k) for k in range(11)}


def quantile(dist, p):
    threshold = sum(dist.values()) * p
    count = 0
    for value in sorted(dist):
        count += dist[value]
        if count >= threshold:
            return value


def compare(other):
    perm = boot = {0: 1}
    for x, y in zip(OWN, other, strict=True):
        t = x + y
        shuffled = {2*k-t: comb(t, k)*comb(20-t, 10-k)
                    for k in range(max(0, t-10), min(t, 10)+1)}
        perm = combine(perm, shuffled)
        boot = combine(combine(boot, weight(x, 1)), weight(y, -1))
    assert sum(perm.values()) == comb(20, 10)**6
    assert sum(boot.values()) == 10**120
    gap = sum(OWN) - sum(other)
    tail = Fraction(sum(w for d, w in perm.items() if d >= gap), sum(perm.values()))
    limits = tuple(quantile(boot, Fraction(i, 40)) for i in (1, 39))
    return gap, limits, tail


if __name__ == "__main__":
    for arm in (SUCCESSOR, ABSENT):
        gap, limits, prob = compare(arm)
        print("difference and percentile endpoints in units of 1/60", gap, limits,
              "one-sided randomization tail", float(prob))
