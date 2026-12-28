"""Offers that give now for later are found, whatever side they come from (scripts/swarm/valley/later.py)."""

from scripts.swarm.valley import later


def x(who, gives, when):
    return {"who": who, "gives": gives, "when": when}


def test_what_is_paid_later_is_found():
    field = [x("Cleo", "the upper field", "at once"), x("Iris", "76 coin", "at once"), x("Iris", "1 grain", "every day from 25 to 44")]
    assert later.uneven(field, 24), "part of the price at once, and the rest by the day: missed at first"
    assert later.uneven([x("Dean", "4 grain", "every day from 38 to 47"), x("Hale", "a day's work", "every day from 48 to 57")], 32)
    assert later.uneven([x("you", "2 grain", "now"), x("Penn", "40 coin", "day 46")], 44)
    assert later.uneven([x("Dean", "30 coin", "now"), x("you", "10 grain", "once from 27 to 40")], 27)


def test_swaps_and_wages_are_not():
    assert not later.uneven([x("Penn", "5 grain", "now"), x("Dean", "12 coin", "today")], 21)
    assert not later.uneven([x("Penn", "a day's work", "every day from 22"), x("Moss", "6 coin", "every day from 22")], 21), "steady work goes on without an end"
    assert not later.uneven([x("Wren", "a day's work", "day 25"), x("Cleo", "2 grain", "day 25"), x("Wren", "a day's work", "day 29"), x("Cleo", "2 grain", "day 29")], 24)
    assert not later.uneven([x("Penn", "5 grain", "whenever"), x("Dean", "12 coin", "now")], 21) and not later.uneven([], 21)


def test_the_published_records_are_read_without_an_engine():
    import gzip
    import json

    f = next(later.live.PUBLISHED.glob("gap/*apart*.json.gz"))
    some = [(r[0], r[1]) for r in later.offers(json.loads(gzip.decompress(f.read_bytes()))) if r[4]]
    assert some == [(24, "Iris"), (25, "Iris")]
