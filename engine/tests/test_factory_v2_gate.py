import json

import pytest

from scripts.swarm.factory import AGENTS, WARMUP
from scripts.swarm.factory_v2.gate import MAX_REJECTED, MIN_MADE, failures, warmup


def _seed(root, rejected=0, made=0, error=None):
    """Write a synthetic warmup with the given totals spread over the first agent-turns."""
    (root / "common").mkdir(parents=True)
    slots = [(t, a) for t in range(1, WARMUP + 1) for a in AGENTS]
    bad, makes = set(slots[:rejected]), set(slots[len(slots) - made :])
    for t in range(1, WARMUP + 1):
        record = {
            "diagnostics": {a: {"outcome": "rejected" if (t, a) in bad else "executed"} for a in AGENTS},
            "turns": {a: [[{"op": "idle"}], "", {"error": error if (t, a) == slots[0] else None}] for a in AGENTS},
            "events": [{"type": "make", "agent": a} for a in AGENTS if (t, a) in makes],
        }  # fmt: skip
        (root / "common" / f"{t:02d}.json").write_text(json.dumps(record))
    return root


def test_limits_are_inclusive(tmp_path):
    counts = warmup(_seed(tmp_path / "s1", rejected=MAX_REJECTED, made=MIN_MADE))
    assert counts == {"turns": 64, "rejected": 16, "made": 16, "makers": 8, "invalid": 0}
    assert failures(counts) == []


@pytest.mark.parametrize(
    "case", [{"rejected": MAX_REJECTED + 1, "made": 30}, {"made": MIN_MADE - 1}, {"made": 30, "error": "timeout"}]
)  # fmt: skip
def test_each_limit_fails_alone(tmp_path, case):
    assert len(failures(warmup(_seed(tmp_path / "s1", **case)))) == 1


def test_incomplete_warmup_is_an_error(tmp_path):
    root = _seed(tmp_path / "s1", made=30)
    (root / "common" / "08.json").unlink()
    with pytest.raises(SystemExit):
        warmup(root)
