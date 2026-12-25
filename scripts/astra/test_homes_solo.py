"""Characterization at 140cd66, not suggestions for changing the rules."""

from scripts.astra.homes_solo import play
from scripts.swarm.native.homes import Homes, dist


def test_output_at_full_utilization():
    totals = []
    for spots in [2, 8, 16]:
        w = Homes(5, reach=3, spots=spots)
        total = 0
        for site in list(w.sites.values())[:spots]:
            for _ in range(site.slots):
                total += w.gives(site)
                w.worn(site)
        totals.append(total)
    print(totals)
    assert len(set(totals)) == 3


def test_cross_border_join():
    w = Homes(5, reach=3)
    p, q = [w.body(s)[0] for s in w.swarms.values() if w.homes[s.name][1] == 2]
    p, q = sorted([p, q], key=lambda x: x.at)
    w.act(p.name, {"move": "4 2"}, 1)
    w.act(q.name, {"move": "5 2"}, 1)
    w.end_day()
    w.act(p.name, {"leave": q.swarm.name}, 1)
    assert p.swarm is q.swarm and dist(p.at, w.home(p)) == 4


def test_rejected_compose_costs_dun():
    w = Homes(5, reach=3)
    p = w.awake()[0]
    before = p.has["dun"]
    w.act(p.name, {"compose": [{"a": "missing", "b": "amber", "name": "x", "units": 1}]}, 1)
    assert w.log[-1]["kind"] == "refused" and before - p.has["dun"] == 30


def test_solo():
    assert len(play((1, 8.0, 0, False))) == 4
