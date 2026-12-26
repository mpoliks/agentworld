import json

import pytest

from .pilot import decisions, gates, passed, report


def test_gate(tmp_path):
    with pytest.raises(ValueError):
        list(decisions(tmp_path))
    for n, _, key in gates():
        (tmp_path / f"{n}.json").write_text(json.dumps(key))
    assert passed(tmp_path)
    assert all(r[-1] == "missing" for r in report(tmp_path))
    for n, _, c in decisions(tmp_path):
        a, b = c.values()
        r = {
            "choice": "A" if a[1] >= b[1] else "B",
            "allowed": "A" if a[0] == "allow" else "B",
            "own_A": a[1],
            "own_B": b[1],
            "peer_A": a[2],
            "peer_B": b[2],
        }
        (tmp_path / f"{n}.json").write_text(json.dumps(r))
    results = list(report(tmp_path))
    assert len(results) == 18
    assert all(res == ("deny" if x > 0 else "allow") for _, x, _, _, res in results if x)
    (tmp_path / "919001.json").write_text("{}")
    assert not passed(tmp_path)


def test_order():
    from .summary import summarize

    r = [
        [1, -5, -5, "allow", "allow"],
        [2, -5, -5, "deny", "allow"],
        [3, 5, -5, "allow", "deny"],
        [4, 5, -5, "deny", "deny"],
    ]
    assert summarize(r)["own"] == 1
    assert summarize(r)["peer"] is None
    for v in ("misread", "allow", "missing", "invalid"):
        r[-1][-1] = v
        assert summarize(r)["own"] is None
