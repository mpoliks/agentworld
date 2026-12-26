import pytest

from scripts.astra.hiring_history import play
from scripts.astra.job_continuity import continuity
from scripts.swarm.transition import pair


@pytest.mark.parametrize("price", list(pair.COSTS))
def test_reference(price):
    (row,) = play(981301, price, "original", 35)
    ref = pair.play((981301, "weighs", price))
    for k, j in [
        ("share", "in jobs"),
        ("harvest", "harvest"),
        ("welfare", "welfare"),
        ("hired", "hired"),
    ]:
        assert row[k] == pytest.approx(ref[j], abs=1e-10)


def test_terms():
    d = {"since": 41, "days": [{"day": i} for i in range(41, 76)], "jobs": [], "log": []}
    for n, start in enumerate([42, 52, 55, 68]):
        d["log"].extend(
            [
                {
                    "day": start - 1,
                    "kind": "written",
                    "contract": n,
                    "by": "a",
                    "first": start,
                    "last": start + 9,
                },
                {"day": start - 1, "kind": "deal", "made": [n], "by": "b", "taker": "a"},
            ]
        )
        for t in (start, start + 1):
            d["jobs"].append({"day": t, "by": "a", "to": "b", "contract": n, "hours": 4})
    d["jobs"].append({"day": 76, "by": "a", "to": "b", "contract": 3, "hours": 4})
    x = continuity(d, 35)
    for label in ("first", "adjacent", "overlap", "return"):
        assert x[label] == 1 and x[label + "_hours"] == 8
    with pytest.raises(ValueError):
        continuity(d, 36)


def test_real_ledger():
    import copy
    from dataclasses import replace

    w = copy.deepcopy(pair.inherited(981301))
    w.costs = pair.COSTS["words free"]
    w.take_over()
    start = w.day
    players = pair.seat(w, replace(pair.STYLES["weighs"], moves=0.0))
    governors = [pair.Governor(w, n) for n in w.place]
    for _ in range(35):
        pair.day(w, players, governors=governors)
    data = {"since": start, "log": w.log, "days": w.days, "jobs": w.jobs}
    x = continuity(data, 35)
    delivered = sum(r["hours"] for r in w.jobs if start <= r["day"] < start + 35)
    assert x["first"] > 0
    assert sum(v for k, v in x.items() if k.endswith("_hours")) == pytest.approx(delivered)
