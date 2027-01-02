import json
from pathlib import Path

from scripts.swarm.native.open_exchange import measure


def score(*events):
    log = [
        {"kind": "give", "day": d, "by": a, "to": b, "what": g, "units": 1} for d, a, b, g in events
    ]
    return measure({"log": log, "minds": ["A", "B"]})["all_pairs"]


def test_exclusions_and_same_direction():
    x = score(
        (1, "A", "machine", "ore"),
        (1, "A", "A", "energy"),
        (1, "A", "B", "energy"),
        (2, "A", "B", "ore"),
    )
    assert x["events"] == 2 and not x["opposite"]


def test_days_and_orientation():
    x = (1, "A", "B", "ore"), (1, "B", "A", "energy")
    assert not score(*x, *x)["repeated"]
    assert not score(*x, (2, "B", "A", "ore"), (2, "A", "B", "energy"))["repeated"]
    lag = score(*x, (2, "A", "B", "ore"), (3, "B", "A", "energy"))
    assert lag["repeated"] and not lag["repeated_same_day"]
    assert score(*x, (2, "A", "B", "ore"), (2, "B", "A", "energy"))["repeated_same_day"]


def test_published_histories():
    root = Path(__file__).resolve().parents[2]
    for path, expected in json.loads(
        (root / "docs/findings/open-exchange.json").read_text()
    ).items():
        expected.pop("sha256")
        assert json.loads(json.dumps(measure(json.loads((root / path).read_bytes())))) == expected
