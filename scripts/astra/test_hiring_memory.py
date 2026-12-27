import csv
import random
from collections import Counter

import pytest

from scripts.astra import hiring_memory as study
from scripts.astra import hiring_summary as summary


@pytest.mark.parametrize(
    ("rule", "t", "answer"),
    [
        ("last20", 21, (0, 0)),
        ("last20", 41, (20, 20)),
        ("last40", 61, (20, 20)),
        ("delete", 60, (0, 0)),
        ("delete", 120, (20, 20)),
        ("helpers_first", 41, (0, 40)),
        ("helpers_first", 61, (60, 40)),
        ("buyer_first", 60, (40, 0)),
        ("buyer_first", 120, (40, 60)),
        ("reset", 61, (60, 60)),
    ],
)
def test_expiry(rule, t, answer):
    assert study.cutoffs(rule, t) == answer


def test_cumulative_matches_direct_updates():
    i = -1
    order = list(study.base.STYLES)
    random.Random(f"h6:memory-order:{i}").shuffle(order)
    totals, counts = Counter(), Counter()
    memories = {s: (Counter(), Counter()) for s in order}
    for r in study.path(i, 25, "all", "free", study.play):
        seed = study.START + study.T * i + r["t"] - 1
        style = study.base.strategy(order, totals, counts, seed)
        expected = study.base.season(seed, style, "learn", *memories[style], study.game.DEAR)
        assert expected.items() <= r.items()
        totals[style] += expected["buyer"]
        counts[style] += 1


def test_checkpoint_and_cache(tmp_path):
    original = study.game.HEAD
    rows = list(study.history(-1))
    assert study.game.HEAD == original
    assert len(rows) == len(study.CELLS) * 120
    assert rows == list(study.history(-1, cached=False))

    def save():
        with (tmp_path / "-1.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)

    save()
    data = summary.read(tmp_path, -1)
    assert sum(r["forced"] for r in data[10, "last20", "target"]) == 12
    data_row = next(r for r in rows if r["rule"] == "reset" and r["arm"] == "free" and r["t"] == 61)
    data_row["messages"] += 1
    save()
    with pytest.raises(ValueError, match="full reset"):
        summary.read(tmp_path, -1)
