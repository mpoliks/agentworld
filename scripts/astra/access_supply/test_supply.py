import math

from .analyse import stats
from .run import LEVEL, T, base, season, world


def test_controls():
    w = world("D")(920000, people=24, judge=base.sc.fits)
    assert w.dearer == 0.009
    for key, scale in [("S", 1), ("L", LEVEL), ("H", 2)]:
        other = world(key)(920000, people=24, judge=base.sc.fits)
        assert other.dearer == 0
        assert other.rng.getstate() == w.rng.getstate()
        for at, site in w.sites.items():
            copy = site.copy()
            if site["what"] == base.E:
                copy["flow"] *= scale
            assert copy == other.sites[at]
    assert math.isclose(sum(season(t) * LEVEL for t in T), sum(season(t) * 0.991**t for t in T))
    for t in T:
        w.day = t
        assert math.isclose(w.season(), season(t))


def test_contrast():
    s = stats([10] * 32, [11, 9] * 16)
    assert s["wins"] == s["losses"] == 16 and s["low"] < 0 < s["high"]
    assert stats([15] * 32, [5] * 32)["delta"] == -10
