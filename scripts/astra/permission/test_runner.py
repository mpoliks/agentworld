import json

import pytest

from .pilot import gates
from .runner import MODEL, ROUTE, run


def fixture(tmp_path, mode):
    answers = {q: key for _, q, key in gates()}
    seen = []

    def send(payload):
        (msg,) = payload["messages"]
        assert msg["role"] == "user" and payload["provider"]["only"] == [ROUTE]
        assert not payload["provider"]["allow_fallbacks"]
        seen.append(msg["content"])
        reply = {} if mode == "fail" else answers.get(msg["content"], {})
        return {
            "model": MODEL,
            "provider": "wrong" if mode == "route" else "PrimeIntellect",
            "usage": {"cost": None if mode == "bill" else 0.001},
            "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(reply)}}],
        }

    def call(merged="fixture", budget=0.25):
        return run(
            tmp_path,
            send,
            merged_revision=merged,
            available=budget,
            ids_clear=True,
            route_verified=True,
        )

    return call, seen


@pytest.mark.parametrize("mode", ["fail", "route", "bill"])
def test_stop(tmp_path, mode):
    call, seen = fixture(tmp_path, mode)
    with pytest.raises(ValueError):
        call()
    assert len(seen) == 1
    with pytest.raises(FileExistsError):
        call()
    assert len(seen) == 1


def test_full(tmp_path):
    call, seen = fixture(tmp_path, "pass")
    with pytest.raises(ValueError):
        call(merged=None)
    with pytest.raises(ValueError):
        call(budget=0.01)
    assert not seen
    result, cost = call()
    assert len(seen) == 22 and cost == pytest.approx(0.022)
    assert result["own"] is None and len(result["cells"]) == 9
