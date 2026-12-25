import ast
import inspect

from scripts.astra.site_access import run
from scripts.astra.site_access.analyse import contrasts, estimate, summarize


def test_policy_one_change():
    old = (
        inspect.getsource(run.sc.build)
        .replace("def build(", "def colocate(")
        .replace("any(z.at == at", "any(z.n > 12 and z.at == at")
    )
    assert ast.dump(ast.parse(old)) == ast.dump(ast.parse(inspect.getsource(run.colocate)))


def test_cross_over():
    def fixture(role):
        return {
            "people": [
                [80 + (20 if role == i // 12 else 0), 0, int(role == i // 12), 0] for i in range(24)
            ],
            "energy": [0] * 4,
        }

    m = summarize({"base": [fixture(-1)]} | {a: [fixture(0), fixture(1)] for a in run.ARMS})
    assert m["PB"]["R"] == 100 and m["PB"]["U"] == 80 and m["PB"]["W"] == 90
    assert contrasts(m)["interaction"]["G"] == 0
    assert contrasts(m)["PB-base"]["G"] == 20
    assert estimate([2] * 24) == [2, 0, 2, 2, 24, 0]


def test_factor_math():
    m = {
        a: {"G": x} for a, x in zip(["base", "IO", "IB", "PO", "PB"], [0, 1, 6, 9, 12], strict=True)
    }
    assert contrasts(m)["interaction"]["G"] == -2
