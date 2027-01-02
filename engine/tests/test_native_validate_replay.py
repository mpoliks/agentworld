"""Replay checks use synthetic mutations and the two public whole records only."""
import gzip
import io
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.swarm.native import validate_replay as replay


@pytest.fixture
def game():
    return {
        "name": "example", "days": 1, "seed": 1, "think_scale": 0.25,
        "minds": {"M": "model"}, "models": {"model": 1}, "designs": {},
        "log": [
            {"kind": "book", "day": 1, "hour": 5, "private": "inventory"},
            {"kind": "look", "day": 1, "hour": 2, "by": "M"},
            {"kind": "day", "day": 2, "hour": 24, "people": {"M": [[1, 2], 1, 400]}, "programs": {}},
        ],
    }


def test_private_books_and_out_of_order_hours_are_part_of_record(game):
    assert replay.validate(game)[2]["people"]["M"][2] == 400


@pytest.mark.parametrize("key", [
    "think", "reasoning_content", "thinking", "apiKey", "provider", "providerRouting",
    "billing", "cost", "cost_ledger", "tokens", "promptTokens", "raw_reply",
    "endpoint", "chainOfThought", "private", "Authorization", "usd", "api",
])
def test_recursive_fields(game, key):
    game["designs"]["x"] = {"nested": [{key: None}]}
    with pytest.raises(replay.Invalid):
        replay.validate(game)


@pytest.mark.parametrize("text", ["<think>hidden", '{"provider":"hidden"}', "Bearer " + "x" * 24])
def test_markers_in_books(game, text):
    game["log"][0]["private"] = text
    with pytest.raises(replay.Invalid):
        replay.validate(game)


def test_wrong_private_context_and_routed_model(game):
    game["log"][1]["private"] = "hidden"
    with pytest.raises(replay.Invalid):
        replay.validate(game)
    del game["log"][1]["private"]
    game.update(minds={"M": "provider/model"}, models={"provider/model": 1})
    with pytest.raises(replay.Invalid):
        replay.validate(game)


def test_arrival_after_snapshot_is_already_in_snapshot(game):
    game["minds"]["N"] = "model"
    game["models"]["model"] = 2
    game["log"][2]["people"]["N"] = [[2, 1], 1, 100]
    game["log"].append({"kind": "arrival", "day": 2, "hour": 0, "name": "N"})
    assert len(replay.validate(game)[2]["people"]) == 2
    game["log"][2]["people"].pop("N")
    with pytest.raises(replay.Invalid):
        replay.validate(game)


@pytest.mark.parametrize("bad", [
    "reversal", "trailing", "missing", "duplicate", "skipped", "nan", "early",
    "horizon", "person", "death", "unknown", "models", "wrong-position", "missing-hour",
])
def test_integrity(game, bad):
    log = game["log"]
    if bad == "reversal":
        log.append(log[0])
    elif bad == "trailing":
        log.append({"kind": "say", "hour": 1, "day": 2})
    elif bad == "missing":
        log.pop()
    elif bad == "duplicate":
        log.append(log[-1])
    elif bad == "skipped":
        log[-1]["day"] = 3
    elif bad == "nan":
        log[0]["hour"] = float("nan")
    elif bad == "early":
        log[1]["day"] = 2
    elif bad == "horizon":
        game["days"] = 2
    elif bad == "person":
        log[-1]["people"] = {}
    elif bad == "death":
        log.insert(2, {"kind": "died", "day": 2, "hour": 24, "name": "M"})
    elif bad == "unknown":
        game["extra"] = "not part of plain"
    elif bad == "models":
        game["models"]["model"] += 1
    elif bad == "missing-hour":
        log[0].pop("hour")
    elif bad == "wrong-position":
        log[-1]["people"]["M"][0] = [1]
    with pytest.raises(replay.Invalid):
        replay.validate(game)


def test_duplicate_keys_and_invalid_cli_do_not_echo_content(tmp_path, monkeypatch, capsys):
    p = tmp_path / "test.json"
    p.write_text('{"do-not-print":1,"do-not-print":2}')
    monkeypatch.setattr(sys, "argv", ["validate_replay", str(p), str(tmp_path / "missing")])
    assert replay.main() == 1
    captured = capsys.readouterr()
    assert "do-not-print" not in captured.out and not captured.err
    assert [json.loads(row)["error"] for row in captured.out.splitlines()] == ["duplicate-key", "parse-or-load"]


@pytest.mark.parametrize(("name", "events", "minds"), [
    ("crews-bare-free-live-shared-1751", 21925, 50), ("open-2101", 18339, 79),
    ("open-2102", 16929, 53),
])
def test_public_records_and_actual_http_route(name, events, minds, monkeypatch):
    """Call the actual request handler in memory, without binding a socket."""
    path = replay.console.recording_path(name)
    assert isinstance(path, Path)
    engine = SimpleNamespace(path_of=replay.console.recording_path)
    handler = replay.console.make_handler(engine)
    # Share the compressed bytes between the CLI checks and the request to avoid a second rebuild.
    cache = handler.worlds_packed
    monkeypatch.setattr(replay.console, "Packed", lambda make: cache)
    result = replay.check(path)
    assert result["ok"] and result["terrain_known"]
    if name.endswith("1751"):
        # Original public bytes from cff017c.
        assert result["sha256"] == "3fb8ee172e08b62b11f901b336d1974ca1dabc8e3e0bb3cf4f00ef8d3cba479f"
    assert (result["events"], result["frames"], result["minds"]) == (events, 30, minds)
    response = bytearray()
    request = f"GET /api/recording?id={name} HTTP/1.0\r\nAccept-Encoding: gzip\r\n\r\n"
    socket = SimpleNamespace(makefile=lambda *_: io.BytesIO(request.encode()), sendall=response.extend)
    handler(socket, ("localhost", 0), None)
    headers, _, body = response.partition(b"\r\n\r\n")
    assert b"200 OK" in headers and b"Content-Encoding: gzip" in headers
    assert body == cache.get(path)
    assert json.loads(gzip.decompress(body))["days"] == [1, 30]
