import ast
import inspect

from scripts.astra.unilateral import run


def test_policy_one_change():
    old = (
        inspect.getsource(run.sc.build)
        .replace("def build(", "def colocate(")
        .replace("any(z.at == at", "any(z.n not in w.open_grants and z.at == at")
    )
    assert ast.dump(ast.parse(old)) == ast.dump(ast.parse(inspect.getsource(run.colocate)))
