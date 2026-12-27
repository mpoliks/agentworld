import csv
from collections import Counter

import pytest

from scripts.astra import hiring_retry as retry
from scripts.astra import hiring_turnover as turnover
from scripts.astra import turnover_summary as summary


def test_rediscovery():
    order = ["jobs", "one", "orders"]
    counts = Counter(jobs=10, orders=10)
    totals = Counter(jobs=80, orders=90)
    assert {retry.choose(order, totals, counts, i, True) for i in range(500)} == {"one"}
    choices = Counter(retry.choose(order, totals, counts, i, False) for i in range(500))
    assert 0 < choices["one"] < 80 and choices["orders"] > 400


def test_successors():
    for i in range(96):
        schedule = turnover.arrivals(i, "overlap")
        for t in (31, 71, 111):
            assert {schedule[t + j * 10][0] for j in range(4)} == set(turnover.ROLES)
    founder = turnover.Participant("Moss")
    founder.successes["one"] = 8
    child = turnover.Participant("Moss", 1, 31)
    assert not child.successes and not child.observations


@pytest.mark.parametrize("name", ["retry", "turnover"])
def test_checkpoints(name, tmp_path):
    module, _ = summary.STUDIES[name]
    rows = list(retry.history(-1, module.RULES, module.pair))
    assert rows == list(retry.history(-1, module.RULES, module.pair, cached=False))
    with (tmp_path / "-1.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    data = summary.read(tmp_path, -1, name)
    if name == "turnover":
        for h in (10, 25):
            for r in data[h, "synchronous", "target"][60:]:
                assert r["same_state"] == 1
            assert data[h, "overlap", "free"][140]["youngest_generation"] == 3
