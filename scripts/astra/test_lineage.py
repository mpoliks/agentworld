from types import SimpleNamespace

import pytest

from scripts.astra.lineage import Observed, category, follow, measure, n
from scripts.swarm.transition.world import Bundle

PAIR = ("Ada", "Alma")
SIGN = (*PAIR, 41, True)


@pytest.mark.parametrize(
    "born,signature,prior,spot,expected",
    [
        (40, None, [], False, "inherited"),
        (41, None, [], False, "unknown"),
        (41, (*PAIR, 40, True), [], False, "unverified"),
        (41, (*PAIR, 41, False), [], False, "unverified"),
        (41, ("Ada", "Other", 41, True), [], False, "changed_party"),
        (41, SIGN, [(41, 41)], False, "continuation"),
        (41, SIGN, [(40, 40)], False, "return"),
        (41, SIGN, [(41, 45)], False, "overlap"),
        (41, SIGN, [], True, "spot_conversion"),
        (41, SIGN, [], False, "new_pair"),
    ],
)
def test_category(born, signature, prior, spot, expected):
    assert category(born, signature, PAIR, prior, spot, 42) == expected


def test_follow():
    assert follow([91] * 5) == "brief"
    assert follow([91, 92, 93, 94, 100]) == "sustained"
    assert follow([90, 91, 92, 93, 100]) == "brief"
    assert follow([92, 93, 94, 95, 96]) == "censored"


def test_grain_and_rejected_offer():
    w = Observed(1, n.SLOPE, n.EIGHT)
    w.seats["Alma"].grain = 10
    k = w.post("Alma", Bundle(grain=1), Bundle(hours=1), times=2)
    before = len(w.events)
    with pytest.raises(ValueError):
        w.take("Alma", k, 2)
    assert len(w.events) == before
    w.take("Ada", k, 2)
    assert w.events[before:] == [(1, PAIR, None, 2)]


def test_lots_are_not_new_pairs():
    c = SimpleNamespace(born=41, terms=SimpleNamespace(last=80))
    w = SimpleNamespace(
        signature_position={1: 0, 2: 0},
        events=[(42, PAIR, k, 2) for k in (1, 2)],
        contracts={1: c, 2: c},
        signed={1: SIGN, 2: SIGN},
        origins={1: PAIR, 2: PAIR},
        days=[{"day": 42, "hours of the employed": 4}],
        welfare=lambda _: {"welfare": 1},
    )
    r = measure(w)
    assert r["starts"] == 1 and r["41-80"]["hours"] == {"new_pair": 4}
    assert r["81-100"]["term_share"] is None
