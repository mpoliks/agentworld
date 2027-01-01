import json
from pathlib import Path

from scripts.swarm.native.crews_walk import audit, classify


def test_timing():
    move = dict(day=1, kind="move", by="A", hour=2, till=4)
    give = dict(day=1, kind="give", to="A", by="B", hour=3)
    log = [
        give, move, give, dict(give, hour=2), dict(give, hour=4),
        dict(give, hour=5), dict(give, day=2), dict(give, to="C"),
        dict(give, by_orders=True, hour=1, till=2),
        dict(give, by_orders=True, hour=1, till=4),
        dict(move, hour=6, till=7), give, dict(give, hour=5),
        dict(give, kind="blow", on="A"),
    ]
    assert classify(log) == {
        2: "walking", 3: "boundary", 4: "boundary", 9: "order_overlap",
        11: "walking", 12: "queued", 13: "walking",
    }


def test_published_record():
    record = Path(__file__).resolve().parents[2] / "outputs/native/whole/crews-bare-free-live-shared-1751.json"
    game = json.loads(record.read_text())
    result = audit(game)
    assert game == json.loads(record.read_text())
    rows = result["rows"]
    assert rows["original"]["rematched"] == 101
    assert rows["walking"]["omitted"] == 48
    assert rows["walking"]["original_swaps_retained"] == 86
    assert rows["walking"]["rematched"] == 90
    assert rows["order_overlap"]["recurring"] == 18
