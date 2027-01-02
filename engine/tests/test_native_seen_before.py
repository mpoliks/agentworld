"""What beings had seen before a saved morning is put together from its days."""

import random

import pytest

from scripts.swarm.native import seen_before as sb


def day(at, rec, **more):
    return {**{k: {} for k in sb.KNOWN}, "known_sites": {"Usk": {at: rec}}, **more}


def test_a_look_from_afar_does_not_take_the_place_of_a_measurement():
    far1, near, far2 = {"measured": False, "looks": "modest crust", "day": 1}, {"measured": True, "what": "sulfur", "day": 2}, {"measured": False, "looks": "scarce crust", "day": 3}
    assert sb.together([day((3, 5), far1), day((3, 5), far2)])["known_sites"]["Usk"][3, 5] == far2
    assert sb.together([day((3, 5), far1), day((3, 5), near), day((3, 5), far2)])["known_sites"]["Usk"][3, 5] == near


def test_what_was_seen_last_counts():
    a, b = ({"Usk": {7: {"at": (1, d), "about": "a mill", "day": d}}} for d in (1, 2))
    got = sb.together([day((3, 5), {"measured": True, "day": 1}, known_machines=a), day((9, 9), {"measured": True, "day": 2}, known_machines=b)])
    assert got["known_machines"]["Usk"][7]["day"] == 2 and set(got["known_sites"]["Usk"]) == {(3, 5), (9, 9)}


class Came:
    def exception(self):
        return None


def test_answers_are_given_out_in_the_order_in_which_they_came():
    looks = [{"by": n, "hour": h} for n, h in (("A", 1.0), ("B", 2.0), ("C", 0.5))]
    f = {n: Came() for n in "ABC"}
    flying = {f[n]: n for n in "CBA"}
    wait = sb.in_order(looks, 0, random.Random(1))
    assert [wait(flying)[0] for _ in range(3)] == [{f["A"]}, {f["B"]}, {f["C"]}]
    assert sb.in_order(looks, 1, random.Random(1))(flying)[0] == {f["A"], f["B"]}  # C was asked for an earlier hour, so it came later
    with pytest.raises(sb.Other, match="A had not been asked yet"):
        sb.in_order(looks, 0, random.Random(1))({f["B"]: "B"})
