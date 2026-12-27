import csv
from collections import Counter

import pytest

from scripts.astra import commercial_records as study
from scripts.astra import hiring_retry as retry
from scripts.astra import records_summary as summary


def test_private_file():
    old = study.Participant("Moss", 1, 31, Counter(one=600), Counter(one=900))
    rows = [(t, "one", 1, 2) for t in range(31, 71)]
    new, n, cost, delivered = study.handover(-1, old, rows, 71, "mandatory")
    assert n == 30 and cost == 1.2 and 0 < delivered <= 30
    assert new.successes["one"] == delivered
    assert new.observations["one"] == 2 * delivered
    assert study.handover(-1, old, rows[-30:], 71, "mandatory")[0] == new
    assert not study.handover(-1, new, [], 111, "mandatory")[0].observations


def test_choice_and_withdrawal():
    rows = [(t, "one", 1, 1) for t in range(1, 11)]
    assert not study.commission("voluntary", 31, rows[:1])
    assert not study.commission("voluntary", 31, rows)
    rows[-1] = (10, "jobs", 1, 1)
    assert study.commission("voluntary", 31, rows) == 0.6
    assert study.commission("withdraw", 100, rows) == 0.6
    assert not study.commission("withdraw", 101, rows)
    assert not study.commission("triple", 31, rows)
    assert not study.commission("never", 31, rows)


def test_lapsed_and_renewed():
    data = [{"fee": f, "available": 1, "delivered": int(f > 0)} for f in (1, 1, 0, 1)]
    counts = summary.adoption(data)
    assert counts["lapsed"] == counts["restarted"] == counts["consecutive"] == 1
    assert not counts["chains"]


def test_checkpoint(tmp_path):
    rows = list(retry.history(-1, study.RULES, study.path))
    assert len(rows) == 3200
    assert rows == list(retry.history(-1, study.RULES, study.path, cached=False))

    def save():
        with (tmp_path / "-1.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)

    save()
    data = summary.read(tmp_path, -1)
    for h in (10, 25):
        assert not any(r["fee"] for r in data[h, "withdraw"][100:])
        assert all(r["fee"] > 0 for r in data[h, "mandatory"] if r["available"])
    rows.pop()
    save()
    with pytest.raises(ValueError, match="incomplete"):
        summary.read(tmp_path, -1)


def test_exact_tie():
    rows = [(t, "one" if t < 5 else "jobs", 1, 1) for t in range(30)]
    for order in (rows, rows[::-1]):
        assert study.commission("voluntary", 31, order) == 0
        assert study.commission("mandatory", 31, order) == 1.2


def test_price_ceiling_and_single_option():
    # For three types Jensen gives an upper bound even at fractional counts.
    for n in range(1, 31):
        assert 270 * n < (90 + 9 * n) * (n + 15)
        rows = [(t, "one", 0, 1) for t in range(n)]
        assert bool(study.commission("voluntary", 31, rows)) == (6 <= n <= 9)
