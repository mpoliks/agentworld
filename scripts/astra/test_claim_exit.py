import pytest

from scripts.astra.claim_exit import choose, count, line, path


def test_tie_and_cost():
    u = line("full", 2, 0)["ce"]
    assert choose(u - 0.01, 0.2, 20, "full", False, 2, 0)[1] == "safe"
    assert choose(u - 0.01, 0.2, 20, "full", True, 2, 0)[2] == 0


@pytest.mark.parametrize("h", [1, 20, 1000])
def test_example(h):
    rows = {(x["pre"], x["post"]): x for x in path(0.912, 0.02, h, 2, 0)}

    def loss(m):
        return rows[m, "full"]["ce"] - rows[m, "none"]["ce"]

    assert loss("pool") - loss("bilateral") == pytest.approx(
        min(0.02, h * (line("full", 2, 0)["ce"] - 0.912))
    )
    assert loss("pool") == loss("flat")
    assert rows["pool", "none"]["lifetime_net"] > rows["bilateral", "none"]["lifetime_net"]
    assert rows["pool", "flat"]["ce"] == rows["pool", "full"]["ce"]


@pytest.mark.parametrize("r,z,n", [(0, 0, 0), (2, 0.5, 0), (2, 0, 60), (4, 0, 370)])
def test_grid(r, z, n):
    x = count(r, z, 20)
    assert x["extra_ce"] == x["extra_material"] == n
    assert x["issuer_loss"] == x["certain_issued"] == x["extra_vs_flat"] == x["free_catchup"] == 0
    assert x["max_per_task"] <= 0.010000001
