"""One fixed Sandbox upkeep boundary. All quantities in hundredths."""
from fractions import Fraction


def integer(n, low, high):
    if type(n) is not int or not low <= n <= high:
        raise ValueError("outside native bounds")
    return n


def charge(base, bonus):
    return max(1, round(Fraction(base * 100, 100 + integer(bonus, 0, 300))))


def local_effect(balance, chars, live_bonus=0, memory_bonus=0):
    """Fixed pre-charge state. Compare actual pages to waiving their fee."""
    if type(balance) is not int or balance < 0:
        raise ValueError("invalid energy")
    pages = (integer(chars, 0, 4800) + 399) // 400
    base = charge(100, live_bonus)
    extra = charge(10 * pages, memory_bonus) if pages else 0
    before, after = balance >= base + extra, balance >= base
    paid = base + extra if before else 0
    waived = base if after else 0
    return dict(pages=pages, fee=extra, newly_awake=after and not before,
                energy_difference=paid-waived)


def sleeping_bound(balance):
    """Living sleeper's day-row energy. Waive only that morning's page fee."""
    integer(balance, 0, 219)
    return int(balance >= 100), int(balance >= 25)
