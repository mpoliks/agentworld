import csv
import random

import pytest

from scripts.astra import exposure as study
from scripts.astra import exposure_summary as summary


def test_dates():
    for i in range(study.N):
        dates = study.dates(i)
        assert len(dates) == 12
        assert dates <= set(range(4, 21))
        assert dates == study.dates(i)


def test_same_memory_replay():
    free = study.initial()
    list(study.phase(-1, free, range(1, 21), "free"))
    duplicate = study.combine(free, free)
    assert duplicate == free
    left = list(study.phase(-1, free, range(21, 121), "free"))
    assert duplicate != free
    assert left == list(study.phase(-1, duplicate, range(21, 121), "target"))
    for r in left:
        seed = study.START - study.T + r["t"] - 1
        explore = random.Random(f"h6:buyer:{seed}").random() < 0.15
        assert r["chosen_target"] == r["targeted"] * (not explore)


def test_swap():
    free = study.initial()
    target = study.initial()
    list(study.phase(-1, free, range(1, 21), "free"))
    list(study.phase(-1, target, range(1, 21), "target"))
    assert free[0] != target[0] and free[1] != target[1]
    assert study.combine(free, target) == (free[0], target[1])
    assert study.combine(target, free) == (target[0], free[1])


def test_checkpoint(tmp_path):
    original = study.game.HEAD
    rows = list(study.history(-1))
    assert study.game.HEAD == original
    assert len(rows) == 920
    dest = tmp_path / "-1.csv"

    def save():
        with dest.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)

    save()
    data = summary.read(tmp_path, -1)
    for (head, arm), games in data.items():
        assert sum(r["forced"] for r in games) == (12 if arm in ("broadcast", "target") else 0)
        assert not any(r["forced"] for r in games[-100:])
    rows.pop()
    save()
    with pytest.raises(ValueError, match="incomplete"):
        summary.read(tmp_path, -1)
