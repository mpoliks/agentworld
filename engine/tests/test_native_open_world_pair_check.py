"""Use only a stress seed. The prospective block stays sealed."""
import pytest

from scripts.swarm.native.handover import OPEN_PANEL, seats
from scripts.swarm.native.open_world import OpenWorld
from scripts.swarm.native.open_world_pair_check import check, check_arrivals


def test_preflight_and_negative_controls():
    a, b = [OpenWorld(5401, people=50) for _ in range(2)]
    b.think_scale = .25
    cast = seats(5401, False, 50, OPEN_PANEL)
    check(a, b, cast, cast.copy())
    with pytest.raises(ValueError, match="seats"):
        check(a, b, cast, cast[::-1])
    b.stores[0]["left"] -= 1
    with pytest.raises(ValueError, match="geography"):
        check(a, b, cast, cast)
    b.stores[0]["left"] += 1
    for _ in range(10):
        a.end_day()
        b.end_day()
        check_arrivals(a, b)
    assert a.arrivals
    b.arrivals[0]["energy"] += 1
    with pytest.raises(ValueError, match="arrival"):
        check_arrivals(a, b)


def test_exogenous_admission_is_independent_of_survival_at_day_40():
    """Controlled occupancy contrast with replace_dead=False emits identical arrivals."""
    a, b = [OpenWorld(5401, people=50) for _ in range(2)]
    for day in (10, 20, 30):
        for w in (a, b):
            w.day = day
            w._process_arrivals()
        check_arrivals(a, b)
    loser = b.awake()[0]
    loser.gone, loser.awake = "died", False
    b.fall(loser)
    for w in (a, b):
        w.day = 40
        w._process_arrivals()
    assert [len(w.arrivals) for w in (a, b)] == [4, 4]
    check_arrivals(a, b)


def test_copy_arm_does_not_shift_newcomer_names_or_endowments_on_seed_5416():
    """Repro from #57 (#8309933031): founder copies must never collide with or shift arrival RNG."""
    from scripts.swarm.native.sandbox import E

    a, b = [OpenWorld(5416, people=150) for _ in range(2)]
    for p in b.awake()[:10]:
        if p.has[E] >= 1000:
            b.do_copy(p, {"units": 5})
    for day in (10, 20, 30, 40):
        for w in (a, b):
            w.day = day
            w._process_arrivals()
        check_arrivals(a, b)
        name_a, name_b = a.arrivals[-1]["name"], b.arrivals[-1]["name"]
        assert name_a == name_b
        pa, pb = a.people[name_a], b.people[name_b]
        assert pa.at == pb.at and pa.has == pb.has and pa.habit == pb.habit
        assert a.temperaments[name_a] == b.temperaments[name_b]
