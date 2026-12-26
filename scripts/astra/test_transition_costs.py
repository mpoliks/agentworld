import pytest

from scripts.astra.transition_costs import COSTS, ledger


@pytest.mark.parametrize(
    "name,daily,job,forecast,meet",
    [("today", 3.5, 4, 5.5, 10), ("words free", 0.875, 0.875, 1.375, 2.5)],
)
def test_private_cost(name, daily, job, forecast, meet):
    for kept in (False, True):
        for known in (False, True):
            x = ledger(COSTS[name], kept, known)
            assert x["lots"] == 3
            assert x["estimated"] == (forecast if kept else daily)
            assert x["actual"] == (job if kept else daily) + (0 if known else meet)
            assert x["farm_tries"] == x["worker_tries"] == 1
