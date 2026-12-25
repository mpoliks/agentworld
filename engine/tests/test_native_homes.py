from collections import Counter

from scripts.swarm.native.homes import Homes, scripted
from scripts.swarm.native.things import dist


def first(w, swarm=0):
    return w.body(list(w.swarms.values())[swarm])


def test_every_quarter_has_the_same_shifts_however_they_are_packed():
    for spots in (2, 8, 16):
        w = Homes(5, spots=spots)
        shifts, sites = Counter(), Counter()
        for s in w.sites.values():
            assert w.quarter(s.at) == w.ground.index(s.kind)
            shifts[s.kind] += s.slots
            sites[s.kind] += 1
        assert set(shifts.values()) == {32} and set(sites.values()) == {spots} and len({s.at for s in w.sites.values()}) == 4 * spots


def test_packing_does_not_change_what_full_use_wears_off():
    left = {}
    for spots in (2, 8, 16):
        w = Homes(5, spots=spots)
        s = w.sites[1]
        for _ in range(s.slots):
            w.worn(s)
        left[spots] = round(w.fill[1], 6)
    assert len(set(left.values())) == 1


def test_no_member_goes_far_from_home_until_it_lives_alone():
    w = Homes(5, reach=3)
    p = first(w)[0]
    home = w.homes[p.swarm.name]
    far = next((x, home[1]) for x in range(w.size) if dist((x, home[1]), home) == 4)
    w.act(p.name, {"move": f"{far[0]} {far[1]}"}, 1.0)
    assert p.at == home and "tiles from home" in w.log[-1]["why"]
    w.act(p.name, {"leave": "alone"}, 1.0)
    w.act(p.name, {"move": f"{far[0]} {far[1]}"}, 1.0)
    assert p.at == far and w.homes[p.swarm.name] == home


def test_work_takes_dun_and_nobody_acts_without_thinking():
    w = Homes(5)
    p = first(w)[0]
    s = next(iter(w.sites.values()))
    p.at = s.at
    before = p.has["dun"]
    w.act(p.name, {"work": 1}, 1.0)
    assert before - p.has["dun"] == 30 and w.work
    for t in ("amber", "blue", "chalk", "dun"):
        w.add(p, t, -p.has[t])
    w.act(p.name, {"note": "still here"}, 1.0)
    assert p.note == "" and w.log[-2]["kind"] == "dull"


def test_scripts_swap_through_the_engine_and_only_when_told():
    w = Homes(1, reach=3)
    scripted(w, days=8, trade=True)
    kinds = Counter(r["kind"] for r in w.log)
    assert kinds["offer"] and kinds["trade"]
    w = Homes(1, reach=3)
    scripted(w, days=8)
    assert not any(r["kind"] in ("offer", "trade") for r in w.log)
