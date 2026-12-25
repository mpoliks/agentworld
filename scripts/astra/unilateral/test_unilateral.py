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


def test_estimates():
    from .analyse import contrasts, metrics, summary

    assert contrasts({"OO": 0, "BO": 1, "OB": 3, "BB": 2}) == {
        "open": 1,
        "blocked": -1,
        "interaction": -2,
    }
    s = summary([-1, 1] * 24)
    assert s["gains"] == s["losses"] == 24 and s["low"] < 0 < s["high"]
    m = metrics({"people": [[i, 0, 0] for i in range(24)], "energy": [0] * 4, "entry": 1})
    assert m["recipients"] == 6 and m["peers"] == 17.5 and m["all_days"] == 11.5


def test_choice():
    import json

    from .choice import cases, prompt, score

    assert len(set(map(prompt, cases()))) == 18
    for c in cases():
        a, b = c.values()
        r = {
            "choice": "A" if a[1] >= b[1] else "B",
            "allowed": "A" if a[0] == "allow" else "B",
            "own_A": a[1],
            "own_B": b[1],
            "peer_A": a[2],
            "peer_B": b[2],
        }
        assert score(c, json.dumps(r)) == (a if a[1] >= b[1] else b)[0]
        assert score(c, json.dumps(r | {"peer_B": 0})) == "misread"
        assert score(c, json.dumps(r | {"own_A": True})) == "invalid"
        assert score(c, json.dumps(r)[:-1] + ',"choice":"B"}') == "invalid"
        assert score(c, "[]") == "invalid"
