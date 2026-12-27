import json
from pathlib import Path
from statistics import mean

import pytest

from scripts.astra import orders_boundaries as cases
from scripts.astra import orders_stress as audit
from scripts.swarm.orders import game as g
from scripts.swarm.orders import players as p

OUT = Path(__file__).resolve().parents[2] / "docs/plans/h6_orders_stress_results"


def test_reproduction_at_audited_revision():
    assert cases.report() == json.loads((OUT / "boundaries.json").read_text())


@pytest.mark.parametrize("price", [g.DEAR, g.CHEAP])
def test_direct_wage_change(price):
    result = json.loads((OUT / "pay.json").read_text())[str(price)]["combined"]
    for wage in (14.4, 17.3):

        def run(seed, key, wage=wage):
            style, bid, _, _ = result[key]

            def factory(world):
                world.deals[1].pay = wage
                return p.Buyer(world, style, bid)

            world = p.play(seed, price, True, style, buyer=factory)
            return world.coin[g.BUYER] / g.ROUNDS

        gap = mean(run(n, "retain") - run(n, "end") for n in audit.TEST)
        assert gap == pytest.approx(result["fixed_wage"][str(wage)]["mean"], abs=1e-9)


def test_controlled_wage_floor():
    for price, expected in [(g.DEAR, 29 / 30), (g.CHEAP, 311 / 300)]:
        assert g.wage(price) - mean(g.EFFORT) - g.usual() - 2 * g.HEAD * price == pytest.approx(
            expected
        )


def test_disjoint():
    assert set(audit.TUNE).isdisjoint(audit.TEST)
    assert set(audit.TUNE).isdisjoint(p.TUNED)
    assert set(audit.TEST).isdisjoint(p.TUNED)
