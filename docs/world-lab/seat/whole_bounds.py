"""WHOLE1 identification bounds. Pure arithmetic, no history loading."""
from fractions import Fraction


def interval(n, endpoint):
    if endpoint is None:
        return 0, n
    low, high = endpoint
    if type(low) is not int or type(high) is not int or not 0 <= low <= high <= n:
        raise ValueError("invalid operation counts")
    return low, high


def bounds(worlds):
    """Seed -> None (growth unknown), or (eligible, A range, B range)."""
    if set(worlds) != set(range(1201, 1209)) or any(type(k) is not int for k in worlds):
        raise ValueError("all eight distinct scheduled worlds required")
    empty, unknown, pairs = [], [], {}
    for seed, row in sorted(worlds.items()):
        if row is None:
            unknown.append(seed)
            continue
        n, a, b = row
        if type(n) is not int or n < 0:
            raise ValueError("invalid cohort")
        al, ah = interval(n, a)
        bl, bh = interval(n, b)
        if not n:
            empty.append(seed)
            continue
        pairs[seed] = Fraction(bl-ah, n), Fraction(bh-al, n)
    k, u = len(pairs), len(unknown)
    low = sum((x for x, _ in pairs.values()), Fraction())
    high = sum((y for _, y in pairs.values()), Fraction())
    return dict(empty=empty, unknown=unknown, pairs=pairs,
                known=(low/k, high/k) if k else None,
                possible=((low-u)/(k+u), (high+u)/(k+u)) if k+u else None,
                undefined_possible=(k == 0))
