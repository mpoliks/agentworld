from itertools import combinations, product

import pytest

from scripts.astra.turns_audit import audit
from scripts.astra.turns_controls import trial
from scripts.swarm.native import hive, problems, things


def test_counts():
    a = audit()
    assert a["rows"]["homes-kept-2-s326"] == [235, 0, 112.11, 8]
    for k in ("awake", "swaps"):
        assert a["tests"][k]["p"] == 2 / 64
        assert min(a["tests"][k]["differences"]) > 0


def test_rates_and_determinism():
    for rate in [0, 0.2, 0.5]:
        args = (884099, rate, ("blue", "dun"), 1.75, 1)
        assert trial(*args) == trial(*args)
        assert things.OFF == hive.OFF == 0.2


def test_small_domains():
    # Direct mathematical definitions, using data only. No submitted programs.
    for name in ["caps", "lines", "steps", "gaps"]:
        if name == "caps":
            domain = [list(p) + [0] * 6 for p in product(range(3), repeat=2)]
        elif name == "lines":
            domain = [list(p) for p in product(range(3), repeat=2)]
        else:
            domain = list(range(1, 10))
        for mask in range(512):
            x = [v for i, v in enumerate(domain) if mask >> i & 1]
            triples = combinations(x, 3)
            if name == "caps":
                bad = any(
                    all(sum(z) % 3 == 0 for z in zip(a, b, c, strict=True)) for a, b, c in triples
                )
            elif name == "lines":
                bad = any(
                    (b[0] - a[0]) * (c[1] - a[1]) == (b[1] - a[1]) * (c[0] - a[0])
                    for a, b, c in triples
                )
            elif name == "steps":
                bad = any(a + c == 2 * b for a, b, c in triples)
            else:
                pairs = list(combinations(x, 2))
                bad = any(b - a == d - c for (a, b), (c, d) in combinations(pairs, 2))
            check = problems.PROBLEMS[name]["check"]
            if bad:
                with pytest.raises(ValueError):
                    check(x)
            else:
                assert check(x) == len(x)
