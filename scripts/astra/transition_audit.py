"""Exploratory offline fixtures for d72808d. No providers, keys or paid calls."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock

from scripts.swarm.firms import hosted
from scripts.swarm.transition import live

EMPTY = '{"think":"wait","acts":[]}'


class Local(live.Voice):
    def __init__(self, path, mode):
        super().__init__(
            "local",
            None,
            path,
            wait=0,
            host=hosted.Host("test/model", "offline", "Local", "fp8", 0, 0),
        )
        self.mode = mode
        self.calls = []
        self.fresh = 0
        self.guard = Lock()

    def send(self, sent):
        raise AssertionError("offline only")

    def __call__(self, payload):
        key = payload["seed"]
        with self.guard:
            self.calls.append(key)
        if self.mode == "down" or (self.mode == "gap" and key.endswith(":41:0:Ada")):
            raise RuntimeError("simulate exhausted retries")
        return super().__call__(payload)

    def attempt(self, sent):
        with self.guard:
            self.fresh += 1
        return (
            {
                "provider": "Local",
                "usage": {"completion_tokens": 900, "prompt_tokens": 2600},
                "choices": [
                    {
                        "message": {
                            "content": {
                                "invalid": "?",
                                "wrong_type": '{"think":"wait","acts":"sell"}',
                            }.get(self.mode, EMPTY)
                        },
                        "finish_reason": "stop",
                    }
                ],
            },
            0,
            None,
        )


def simulate(path, mode, days):
    service = Local(path, mode)
    x = live.Live({"local": service}, seed=1)
    for _ in range(days):
        x.day()
    report = x.report()
    rows = [d for d in x.w.days if d["day"] >= x.since]
    assert len(rows) == days

    def hours(group, key):
        return round(sum(d.get(key, 0) for d in group), 4)

    return {
        "calls": len(service.calls),
        "uncached": service.fresh,
        "rows": report["turns"],
        "unread": report["unread"],
        "last_not_asked": report["not asked"],
        "welfare": report["welfare"],
        "fuel": hours(rows, "burnt by agents"),
        "employed": hours(rows, "hours of the employed"),
        "spot": hours(rows, "hours by the day"),
        "post80": hours([d for d in rows if d["day"] > 80], "hours of the employed"),
    }


def audit():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        results = {
            mode: simulate(root / mode, mode, 5)
            for mode in ("empty", "invalid", "down", "gap", "wrong_type")
        }
        results["rerun_clean"] = simulate(root / "empty", "empty", 5)
        results["rerun_gap"] = simulate(root / "gap", "empty", 5)
        results["silent60"] = simulate(root / "silent60", "empty", 60)
        assert results["rerun_clean"]["uncached"] == 0
        assert results["gap"]["rows"] == results["gap"]["calls"] - 1
        assert results["down"]["calls"] == results["empty"]["calls"] == 480
        assert results["invalid"]["unread"] == 480
        assert results["silent60"]["employed"] > 0
        return results


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
