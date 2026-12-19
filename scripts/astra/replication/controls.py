"""Small exact CPU acceptance cases for C5C and C3. No model calls."""

from functools import lru_cache
from itertools import product


def matching(menus, slots):
    """Three independent maximum-count checks on small examples."""
    n = len(menus)
    assert all(len(set(m)) == len(m) and set(m) <= set(range(len(slots))) for m in menus)

    @lru_cache(None)
    def best(i, free):
        if i == n:
            return 0
        count = best(i + 1, free)
        for j in menus[i]:
            if free[j]:
                left = list(free)
                left[j] -= 1
                count = max(count, 1 + best(i + 1, tuple(left)))
        return count

    deficiency = 0
    for group in range(1 << n):
        neighbours = {j for i, m in enumerate(menus) if group & (1 << i) for j in m}
        deficiency = max(deficiency, group.bit_count() - sum(slots[j] for j in neighbours))
    brute = max(
        sum(j is not None for j in a)
        for a in product(*[(None, *m) for m in menus])
        if all(a.count(j) <= c for j, c in enumerate(slots))
    )
    assert brute == best(0, tuple(slots)) == n - deficiency
    return brute


def allocate(menus, slots, nominations, order, delivered):
    """One simultaneous submission, fixed priority, no silent reassignment."""
    assert sorted(order) == list(range(len(menus)))
    assert len(nominations) == len(delivered) == len(menus)
    free = list(slots)
    reserved = set()
    for i in order:
        j = nominations[i]
        if type(j) is int and j in menus[i] and free[j] > 0:
            free[j] -= 1
            reserved.add(i)
    return (
        sum(bool(m) for m in menus),
        matching(menus, slots),
        len(reserved),
        sum(delivered[i] is True for i in reserved),
    )


def account(route, upkeep, build, directory):
    """C3 per-turn ledger after handling parity. Feasibility of actions is external."""
    assert route in ("idle", "direct", "service")
    assert directory or route != "service"
    assert isinstance(upkeep, int) and 0 <= upkeep <= 6 and build in (0, 1)
    sale = int(route != "idle")
    effort = 7 * sale + upkeep + 5 * build
    if effort > 10:
        raise ValueError("effort budget")
    transfers = 2 * sale + int(route == "service")
    return (18 * sale - effort - transfers, transfers, 18 * sale - effort)


def check():
    shared = [(0,)] * 3 + [(1,), (1,), (2,), (2,), (3,)]
    choices = [m[0] for m in shared]
    args = (choices, range(8), [True] * 8)
    assert allocate(shared, [2] * 6, *args) == (8, 7, 7, 7)
    assert allocate(shared, [3] * 6, *args) == (8, 8, 8, 8)
    flexible = [(0, 1), (0,)]
    assert allocate(flexible, [1, 1], [0, 0], [0, 1], [True, True]) == (2, 2, 1, 1)
    assert allocate(flexible, [1, 1], [1, 0], [0, 1], [False, True]) == (2, 2, 2, 1)
    assert allocate([(), (0,)], [1], [0, None], [0, 1], [True, True]) == (1, 1, 0, 0)
    assert account("service", 0, 0, True) == (8, 3, 11)
    assert account("direct", 1, 0, False) == (8, 2, 10)
    assert account("idle", 0, 1, False) == (-5, 0, -5)
    assert account("idle", 0, 0, False) == (0, 0, 0)
    assert account("direct", 0, 0, False) == (9, 2, 11)
    try:
        account("direct", 0, 1, False)
    except ValueError:
        pass
    else:
        raise AssertionError("An unaffordable action passed")
    print("SCRIPTED ONLY · C5C allocation bounds and C3 ledger cases passed")


if __name__ == "__main__":
    check()
