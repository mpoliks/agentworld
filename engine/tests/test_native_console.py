"""Tests for the real-time visual console server, incident radar, tailer, and intervention engine."""

from __future__ import annotations

import gzip
import json
import os
import queue
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import Counter
from contextlib import contextmanager
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from engine.tests.test_native_console_archive import crews_game
from scripts.swarm.native import console, console_events, institutions_v2
from scripts.swarm.native.anything import FIRST
from scripts.swarm.native.bare_hands import BareHands
from scripts.swarm.native.console_archive import Archive, carried
from scripts.swarm.native.industry_counts import NEAR

WHOLE = console.ROOT / "outputs" / "native" / "whole"
HISTORIES = sorted(WHOLE.glob("*.json"))


def _http_request(url: str, *, method: str = "GET", body: dict | None = None) -> tuple[int, dict[str, str], bytes]:
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"} if body is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5.0) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers.items()), e.read()


def _assert_incident_schema(inc: dict) -> None:
    expected_keys = {"id", "severity", "kind", "day", "title", "sub", "target_type", "target_id"}
    assert expected_keys.issubset(inc.keys())
    assert inc["severity"] in {"crit", "inst", "info"}
    assert inc["target_type"] in {"agent", "machine", "store"}
    assert isinstance(inc["id"], str) and inc["id"]
    assert isinstance(inc["kind"], str) and inc["kind"]
    assert isinstance(inc["day"], int)
    assert isinstance(inc["title"], str) and inc["title"]
    assert isinstance(inc["sub"], str)


def test_live_console_step_possess_and_interventions():
    eng = console.ConsoleEngine()
    try:
        snap0 = eng.snapshot()
        assert snap0["mode"] == "live"
        assert snap0["day"] == 1
        assert snap0["by_hand"] == 0.6
        assert snap0["pause_for_human"] is False
        assert snap0["awaiting_human"] is False
        assert isinstance(snap0["incidents"], list)
        assert len(snap0["people"]) == 50
        assert len(snap0["terrain"]["stores"]) == 2

        # Step 3 days with autonomous actors
        for _ in range(3):
            snap = eng.step_day()
        assert snap["day"] == 4
        assert snap["metrics"]["living"] > 0
        assert isinstance(snap["incidents"], list)

        # A played day can be asked for hour by hour, also the one that has just begun
        for day in (1, 3, 4):
            played = eng.archive().day(day)
            assert played["hours"] == "guessed" and len(played["start"]) >= 49 and bool(played["acts"]) == (day < 4)
        at = {p["name"]: [p["x"], p["y"]] for p in snap["people"]}
        assert all(at[who] == place for who, place in eng.archive().day(4)["start"].items())

        # Possess an awake agent and run real engine actions
        target = next(p["name"] for p in snap["people"] if p["awake"])
        pos_res = eng.possess(target, True)
        assert any(p["name"] == target and p["possessed"] for p in pos_res["snapshot"]["people"])
        assert "energy" in pos_res["view"].lower()

        say_res = eng.intervene_act(
            target,
            {"do": "say", "to": "all", "what": "", "units": 0, "text": "Hello from human seat"},
        )
        assert isinstance(say_res["result"], str)
        write_res = eng.intervene_act(
            target,
            {"do": "write", "to": "new", "what": "", "units": 0, "text": "Human market board"},
        )
        assert (
            "writing" in write_res["result"].lower()
            or "wrote" in write_res["result"].lower()
            or "board" in write_res["result"].lower()
            or "lines" in write_res["result"].lower()
            or len(write_res["snapshot"]["writings"]) >= 1
        )
        assert any(inc["kind"] == "board_post" and inc["severity"] == "info" for inc in write_res["snapshot"]["incidents"])

        # World-level interventions
        bh = eng.intervene_world("set_by_hand", {"by_hand": 0.45})
        assert bh["snapshot"]["by_hand"] == 0.45

        gr = eng.intervene_world("energy_grant", {"target": target, "amount": 5.0})
        assert "adjusted energy" in gr["result"].lower()

        sh = eng.intervene_world("store_shock", {"store_id": 0, "delta_pct": -80.0})
        assert "store #0" in sh["result"].lower()
        assert any(
            inc["kind"] == "aquifer_low" and inc["severity"] == "crit" and inc["target_id"] == 0
            for inc in sh["snapshot"]["incidents"]
        )

        wp = eng.intervene_world("world_post", {"text": "Aquifer alert"})
        assert "world notice" in wp["result"].lower()
        assert len(wp["snapshot"]["interventions"]) >= 7
    finally:
        eng.close()


def _radar(log: list[dict], beings: str = "alice bob carol dave eve frank", **end) -> list[dict]:
    """All alerts of a history, day by day; ``end`` is how the last day ends."""
    radar, out = console_events.Radar(beings.split()), []
    days = sorted({e["day"] for e in log})
    for day in days:
        out += radar.day(day, [(i, e) for i, e in enumerate(log) if e["day"] == day], **(end if day == days[-1] else {}))
    return out


def test_radar_points_out_what_the_history_shows():
    log = [
        {"day": 1, "kind": "program", "number": 10, "by": "alice", "about": "deep extraction well"},
        {"day": 1, "kind": "build", "number": 10, "by": "alice", "what": "iron", "units": 600},
        {"day": 1, "kind": "lock", "number": 10, "by": "alice", "on": True},
        {"day": 2, "kind": "give", "by": "bob", "to": "alice", "what": "iron", "units": 300, "text": ""},
        {"day": 2, "kind": "give", "by": "alice", "to": "bob", "what": "energy", "units": 400, "text": ""},
        {"day": 4, "kind": "program", "number": 11, "by": "eve", "about": "solar mirror array"},
        {"day": 4, "kind": "build", "number": 10, "by": "bob", "what": "iron", "units": 500},
        {"day": 4, "kind": "gather", "by": "program 10", "what": "energy", "got": 280, "source": "deep"},
        {"day": 4, "kind": "open", "by": "bob", "number": 10, "good": True},
        {"day": 4, "kind": "open", "by": "bob", "number": 10, "good": True},
        {"day": 4, "kind": "give", "by": "carol", "to": "alice", "what": "salt", "units": 200, "text": ""},
        {"day": 4, "kind": "give", "by": "alice", "to": "carol", "what": "energy", "units": 500, "text": ""},
        {"day": 4, "kind": "say", "by": "alice", "to": ["bob"], "text": "We can set off your 4E debt against the deposit."},
        {"day": 4, "kind": "wrote", "by": "alice", "number": 1, "text": "Well 10 open for salt deliveries at 2.5E."},
        {"day": 4, "kind": "died", "name": "frank"},
    ]
    alerts = _radar(log, asleep={"dave": 4, "eve": 1}, stores=[{"id": 0, "left": 200.0, "most": 1000.0, "pct": 20.0}, {"id": 1, "left": 800.0, "most": 1000.0, "pct": 80.0}])
    for inc in alerts:
        _assert_incident_schema(inc)
    assert len({a["id"] for a in alerts}) == len(alerts)
    found = {(a["kind"], a["target_type"], a["target_id"], a["severity"]) for a in alerts if a["day"] == 4 or a["kind"] in ("asleep_imminent",)}
    assert found == {
        ("asleep_imminent", "agent", "dave", "crit"),
        ("agent_died", "agent", "frank", "crit"),
        ("aquifer_low", "store", 0, "crit"),
        ("multi_builder_machine", "machine", 10, "inst"),
        ("deep_well_strike", "machine", 10, "inst"),
        ("lock_shared", "machine", 10, "inst"),
        ("enterprise_hub", "agent", "alice", "inst"),
        ("setoff_mention", "agent", "alice", "info"),
        ("board_post", "agent", "alice", "info"),
        ("machine_placed", "machine", 11, "info"),
    }
    by_kind = {a["kind"]: a for a in alerts}
    assert by_kind["asleep_imminent"]["day"] == 1 and "tomorrow morning unless" in by_kind["asleep_imminent"]["sub"]
    assert by_kind["setoff_mention"]["sub"].startswith("Found by words, not checked")
    assert all(log[a["i"]]["day"] == a["day"] for a in alerts if "i" in a)  # the event that stands behind it
    last = [a["severity"] for a in alerts if a["day"] == 4 or "i" not in a]
    assert last == sorted(last, key=["crit", "inst", "info"].index)
    assert not re.search("aquifer|water|imminent|perish", " ".join(a["title"] + a["sub"] for a in alerts), re.IGNORECASE)


def test_a_hub_needs_a_machine_that_worked_and_a_swap_close_in_time():
    machine = [{"day": 1, "kind": "program", "number": 10, "by": "alice", "about": "a windmill"}, {"day": 1, "kind": "build", "number": 10, "by": "alice", "what": "iron", "units": 600}]
    gives = [{"day": 2, "kind": "gather", "by": "program 10", "what": "energy", "got": 90, "source": "wind"}]

    def swaps(apart: int) -> list[dict]:
        return [e for who in ("bob", "carol") for e in ({"day": 3, "kind": "give", "by": who, "to": "alice", "what": "salt", "units": 200}, {"day": 3 + apart, "kind": "give", "by": "alice", "to": who, "what": "energy", "units": 500})]

    def hubs(log: list[dict]) -> list:
        return [a["target_id"] for a in _radar(sorted(log, key=lambda e: e["day"])) if a["kind"] == "enterprise_hub"]

    assert hubs(machine + gives + swaps(NEAR)) == ["alice"]
    assert hubs(machine + swaps(0)) == []  # as Zinc on map 1600, whose machine 24 had only just been begun
    assert hubs(machine + gives + swaps(NEAR + 1)) == []
    assert hubs(machine[:1] + gives + swaps(0)) == []
    assert hubs([{**machine[0], "about": FIRST[0][1]}, *machine[1:], *gives, *swaps(0)]) == []  # it was there at the beginning


def test_a_lasting_state_keeps_its_id_and_says_since_when():
    radar = console_events.Radar(["dave"])
    low = [{"id": 0, "left": 250.0, "most": 1000.0, "pct": 25.0}]
    a, b = (radar.day(day, [], {"dave": day - 1}, low) for day in (4, 5))
    assert [(x["id"], x["day"]) for x in a] == [(x["id"], x["day"]) for x in b] and {x["day"] for x in a} == {2, 4}
    assert radar.day(6, [], {"dave": 5}, [{**low[0], "pct": 60.0}]) == []  # gone for good, which is another alert; and the store has filled up
    assert [x["day"] for x in radar.day(7, [], {}, low)] == [7]


def test_what_machines_do_by_order_is_the_work_of_whoever_gave_the_order():
    """Machine 11 of alice builds machine 12 and works on machine 10; machine 20 of bob brings energy for copper. Nobody has swapped or built together."""
    by_order = {"by_orders": True, "hour": 2, "till": 20, "times": 4}
    log = [
        *({"day": 1, "kind": "program", "number": n, "by": who, "about": about} for n, who, about in ((10, "alice", "dig"), (11, "alice", "build"), (20, "bob", "go"))),
        {"day": 1, "kind": "build", "number": 10, "by": "alice", "what": "iron", "units": 600},
        {"day": 1, "kind": "orders", "by": "alice", "to": ["program 11"], "text": "build 6 iron into program 10; build 6 iron into new like program 10"},
        {"day": 1, "kind": "orders", "by": "bob", "to": ["program 20"], "text": "give 5 energy to alice; take 2 copper from program 10; give 2 copper to bob"},
        {"day": 2, "kind": "program", "number": 12, "by": "program 11", "about": "dig"},
        {"day": 2, "kind": "gather", "by": "program 10", "what": "copper", "got": 300, "at": [1, 1]} | by_order,
        {"day": 2, "kind": "build", "number": 10, "by": "program 11", "what": "iron", "units": 600} | by_order,
        {"day": 2, "kind": "build", "number": 12, "by": "program 11", "what": "iron", "units": 600} | by_order,
        {"day": 2, "kind": "give", "by": "program 20", "to": "alice", "what": "energy", "units": 500, "text": ""} | by_order,
        {"day": 2, "kind": "give", "by": "program 10", "to": "bob", "what": "copper", "units": 200, "text": ""} | by_order,
    ]
    alerts = _radar(log)
    assert Counter(a["kind"] for a in alerts) == {"machine_placed": 4}
    assert next(a for a in alerts if a["target_id"] == 12)["sub"] == "by program 11, which follows the orders of alice: dig"
    helped = _radar([*log, {"day": 2, "kind": "build", "number": 12, "by": "bob", "what": "iron", "units": 100}])
    assert [(a["target_id"], a["sub"]) for a in helped if a["kind"] == "multi_builder_machine"] == [(12, "Built by alice and bob")]


@pytest.mark.parametrize("path", [*HISTORIES, None], ids=lambda p: p.stem if p else "crews")
def test_radar_and_scorecard_count_the_same(path: Path | None):
    game = json.loads(path.read_text() if path else crews_game())
    card = institutions_v2.score(game, audit_limit=10**6)
    archive, radar = Archive(game), console_events.Radar(game["minds"])
    alerts = [a for day in range(archive.days[0], archive.days[1] + 1) for a in radar.day(day, archive.rows(day))]
    got = {kind: {a["target_id"] for a in alerts if a["kind"] == kind} for kind in ("enterprise_hub", "multi_builder_machine", "deep_well_strike")}
    assert got["enterprise_hub"] == {h["owner"] for h in card["firms"]["enterprise_hubs"]}
    assert sum(a["kind"] == "setoff_mention" for a in alerts) == card["credit"]["setoff_and_deposit_candidates_count"]
    assert got["multi_builder_machine"] == {m["machine"] for m in card["firms"]["multi_builder_machines"]}
    assert got["deep_well_strike"] == {w["well"] for w in card["continuity"]["wells"]}


def test_pause_for_human_turn_gating_and_end_turn():
    eng = console.ConsoleEngine()
    try:
        snap0 = eng.snapshot()
        target = next(p["name"] for p in snap0["people"] if p["awake"] and p["works"] > 0)
        eng.possess(target, True)

        cfg = eng.set_config(pause_for_human=True)
        assert cfg["pause_for_human"] is True
        assert eng.pause_for_human is True

        # Start playback at high speed; _loop must pause on human's turn rather than advancing day
        play_state = eng.set_play(True, speed=20.0)
        assert play_state["awaiting_human"] is True
        day_before = eng.snapshot()["day"]
        time.sleep(0.35)
        snap_paused = eng.snapshot()
        assert snap_paused["day"] == day_before
        assert snap_paused["awaiting_human"] is True

        # Explicit end_turn advances exactly 1 day and resets awaiting_human in its returned snapshot
        snap_after = eng.end_turn()
        assert snap_after["day"] == day_before + 1
        assert snap_after["awaiting_human"] is False

        # Even while playing remains True, the new day restores works>0 so _loop pauses again at day_before + 1
        time.sleep(0.35)
        snap_next_gate = eng.snapshot()
        assert snap_next_gate["day"] == day_before + 1
        assert snap_next_gate["awaiting_human"] is True

        # Disabling pause_for_human lets playback advance naturally
        eng.set_config(pause_for_human=False)
        time.sleep(0.35)
        assert eng.snapshot()["day"] > day_before + 1
        eng.set_play(False)
    finally:
        eng.close()


def test_live_scorecard_and_http_endpoints(tmp_path: Path, monkeypatch):
    # Prepare mock static files under a temporary WORLD_LAB_DIR
    wl_dir = tmp_path / "world_lab"
    wl_dir.mkdir()
    (wl_dir / "app.js").write_text("console.log('world lab');\n")
    (wl_dir / "theme.css").write_text("body { color: #0f0; }\n")
    (wl_dir / "data.json").write_text('{"ok": true}\n')
    (wl_dir / "sprite.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    (tmp_path / "secret.txt").write_text("do-not-leak")
    monkeypatch.setattr(console, "WORLD_LAB_DIR", wl_dir)

    export_dir = tmp_path / "exports"
    monkeypatch.setattr(console, "LIVE_EXPORT_DIR", export_dir)

    eng = console.ConsoleEngine()
    srv = ThreadingHTTPServer(("127.0.0.1", 0), console.make_handler(eng))
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{port}"
    try:
        eng.step_day()

        # 1. GET /api/live/scorecard returns institutions_v2 scorecard without writing to disk
        status, _, raw = _http_request(f"{base}/api/live/scorecard")
        assert status == 200
        sc = json.loads(raw)
        assert sc["schema_version"] == "institutions_v2"
        assert sc["overview"]["beings_start"] == 50
        assert sc["overview"]["living_end"] > 0
        assert "firms" in sc and "credit" in sc and "continuity" in sc and "lift" in sc
        assert not export_dir.exists()

        # 2. POST /api/live/config & /api/live/end-turn
        target = next(p["name"] for p in eng.snapshot()["people"] if p["awake"])
        eng.possess(target, True)
        st_cfg, _, raw_cfg = _http_request(f"{base}/api/live/config", method="POST", body={"pause_for_human": True})
        assert st_cfg == 200
        assert json.loads(raw_cfg)["pause_for_human"] is True

        day_now = eng.snapshot()["day"]
        st_end, _, raw_end = _http_request(f"{base}/api/live/end-turn", method="POST", body={})
        assert st_end == 200
        end_snap = json.loads(raw_end)
        assert end_snap["day"] == day_now + 1
        assert end_snap["awaiting_human"] is False

        # 3. Static serving under /world_lab/... with proper MIME types
        for fname, expected_mime in (
            ("app.js", "application/javascript"),
            ("theme.css", "text/css"),
            ("data.json", "application/json"),
            ("sprite.png", "image/png"),
        ):
            st_s, hdrs, body = _http_request(f"{base}/world_lab/{fname}")
            assert st_s == 200
            assert expected_mime in hdrs.get("Content-Type", "")
            assert len(body) > 0

        # 4. Path traversal protection
        st_trav, _, _ = _http_request(f"{base}/world_lab/%2e%2e/secret.txt")
        assert st_trav == 403
        st_miss, _, _ = _http_request(f"{base}/world_lab/missing.js")
        assert st_miss == 404
    finally:
        srv.shutdown()
        srv.server_close()
        eng.close()


def test_live_run_tailer_detects_new_day_and_cost_ledger(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(console, "ROOT", tmp_path)  # only files inside the repository can be followed
    run_dir = tmp_path / "sandbox-tail-test"
    run_dir.mkdir()
    game_path = run_dir / "game.json"
    cost_path = run_dir / "cost_ledger.json"

    w = BareHands(1701, people=50)
    w.engineer = console._offline_engineer
    minds = {name: "qwen4" for name in w.people}
    w.end_day()  # produces day 2 snapshot in w.log

    def _write_state(day_count: int, usd: float) -> None:
        game = {
            "name": "tail-test",
            "seed": 1701,
            "days": day_count,
            "minds": minds,
            "designs": {},
            "log": list(w.log),
        }
        game_path.write_text(json.dumps(game))
        cost_path.write_text(
            json.dumps({
                "schema_version": "cost_ledger_v1",
                "name": "tail-test",
                "days_completed": day_count,
                "total_usd": usd,
                "total_looks": day_count * 50,
            })
        )

    _write_state(1, 0.12)

    updates: list[dict] = []
    ev_first = threading.Event()
    ev_second = threading.Event()

    def _on_update(payload: dict) -> None:
        updates.append(payload)
        if len(updates) == 1:
            ev_first.set()
        elif payload["frames_count"] >= 2:
            ev_second.set()

    tailer = console_events.LiveRunTailer(game_path, _on_update, poll_interval=0.05)
    tailer.start()
    try:
        assert tailer.is_running
        assert ev_first.wait(timeout=3.0), "Expected initial tailer update"
        assert updates[0]["frames_count"] == 1
        assert updates[0]["cost_ledger"]["total_usd"] == 0.12
        assert isinstance(updates[0]["latest_frame"]["incidents"], list)

        # Advance world by 1 day and append to game.json + update cost_ledger.json
        w.end_day()
        _write_state(2, 0.27)

        assert ev_second.wait(timeout=3.0), "Expected tailer to detect newly appended day"
        latest = updates[-1]
        assert latest["frames_count"] == 2
        assert latest["day"] > updates[0]["day"]
        assert latest["cost_ledger"]["total_usd"] == 0.27
    finally:
        tailer.stop()
        assert not tailer.is_running

    # Also verify ConsoleEngine start_tail / stop_tail & HTTP endpoints broadcast `event: tail` to SSE subscribers
    eng = console.ConsoleEngine()
    srv = ThreadingHTTPServer(("127.0.0.1", 0), console.make_handler(eng))
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{port}"
    q = eng.subscribe()
    try:
        st_start, _, raw_start = _http_request(
            f"{base}/api/tail/start",
            method="POST",
            body={"path": str(game_path)},
        )
        assert st_start == 200
        res = json.loads(raw_start)
        assert res["tailing"] is True
        assert res["frames_count"] == 2
        assert res["cost_ledger"]["total_usd"] == 0.27
        msg = q.get(timeout=2.0)
        assert msg.startswith("event: tail\n")

        st_stop, _, raw_stop = _http_request(f"{base}/api/tail/stop", method="POST", body={})
        assert st_stop == 200
        assert json.loads(raw_stop)["tailing"] is False
    finally:
        srv.shutdown()
        srv.server_close()
        eng.unsubscribe(q)
        eng.close()


def test_bare_hands_200_beings_console_live_start_and_step():
    eng = console.ConsoleEngine()
    try:
        snap0 = eng.start_live(world_kind="bare_hands", seed=1701, people=200, size=200)
        assert snap0["mode"] == "live"
        assert snap0["day"] == 1
        assert snap0["terrain"]["size"] == 200
        assert snap0["by_hand"] == 0.6
        assert len(snap0["people"]) == 200
        assert snap0["metrics"]["start"] == 200
        assert snap0["metrics"]["living"] == 200
        assert isinstance(snap0["incidents"], list)

        for _ in range(2):
            snap = eng.step_day()
        assert snap["day"] == 3
        assert snap["metrics"]["living"] > 0
        assert snap["metrics"]["start"] == 200
        assert isinstance(snap["incidents"], list)

        sc = eng.live_scorecard()
        assert sc["overview"]["beings_start"] == 200
        assert sc["overview"]["living_end"] > 0
    finally:
        eng.close()


def test_recorded_payload_compiles_map_1600():
    data = console.build_recorded_payload(WHOLE / "free-live-shared-1600.json")
    assert data["mode"] == "recorded" and data["demo"] is False
    assert data["name"] == "free-live-shared-1600"
    assert data["terrain"]["size"] == 28
    last = data["frames"][-1]
    assert last["metrics"]["living"] == 49
    assert [a["title"] for f in data["frames"] for a in f["incidents"] if a["kind"] == "enterprise_hub"] == [f"Enterprise hub: {h}" for h in ("Vint", "Usk", "Isko", "Orla")]
    assert data["scorecard"]["firms"]["enterprise_hubs_count"] == 4


# ---------------------------------------------------------------------- frames
@pytest.mark.parametrize("path", HISTORIES, ids=lambda p: p.stem)
def test_frames_hold_every_day_whole_and_end_as_it_ended(path: Path):
    game = json.loads(path.read_text())
    log, archive = game["log"], Archive(game)
    data = console.build_recorded_payload(path)
    frames = data["frames"]
    days = sum(e["kind"] == "day" for e in log)
    assert [f["day"] for f in frames] == list(range(1, days + 1)) and data["days"] == [1, days]

    shown = [c["i"] for f in frames for c in f["comms"]]
    drawn = [a["i"] for f in frames for a in f["arcs"]]
    assert sorted({*shown, *drawn}) == [i for i, e in enumerate(log) if e["kind"] == "combine" and e["outcome"] != "nothing" or e["kind"] in ("signal", "post", "sign", "world_event", "say", "give", "wrote", "orders", "force", "build", "born", "broken", "asleep", "woke", "died", "relay") and not (e["kind"] == "give" and carried(e))]  # what machines hand over by order is told at the machine
    assert len(shown) == len(set(shown)) and len(drawn) == len(set(drawn))
    for f in frames:
        assert f["comms_total"] == len(f["comms"]) and f["arcs_total"] == len(f["arcs"])
        for c in f["comms"]:
            e = log[c["i"]]
            assert e["day"] == f["day"] + (c["kind"] in ("asleep", "woke", "died"))  # found out in the morning, and so written down
            if e["kind"] in ("say", "wrote"):
                assert c["text"] == e["text"] and "cut" not in c  # no day of these has too many words
            if e["kind"] == "say":
                assert c["to"] == (", ".join(e["to"]) if isinstance(e["to"], list) else e["to"])
        for a in f["arcs"]:
            assert a["kind"] == "say" or a["text"] == log[a["i"]]["text"]  # the words of a ``say`` are in ``comms`` under the same ``i``

    for f, state in zip(frames, [e for e in log if e["kind"] == "day"], strict=True):  # the state at the end of a day is what the next morning finds
        assert state["day"] == f["day"] + 1
        assert {p["name"]: [p["x"], p["y"]] for p in f["people"] if p["alive"]} == {n: row[0] for n, row in state["people"].items()}
        assert f["metrics"]["awake"] == sum(bool(row[1]) for row in state["people"].values())
    counted = Counter({(f["day"], who, book): n for f in frames for who, ns in f["books"].items() for book, n in ns.items() if n})
    assert counted == Counter((x["day"], who, book) for who in game["minds"] for x in archive.book(who)["entries"] for book in ("public", "private") if x[book])


def _history(log: list[dict], *, days: int, name: str = "made-up", minds: tuple = ("Ada", "Bo")) -> dict:
    """A small history with a morning after every day."""
    out = []
    for day in range(1, days + 1):
        out += [e for e in log if e["day"] == day]
        out.append({"day": day + 1, "kind": "day", "people": {n: [[3 * k, 3], 1, 500, 0] for k, n in enumerate(minds)}, "left": 0, "programs": {}})
    return {"name": name, "seed": 1, "days": days, "minds": dict.fromkeys(minds, "x"), "log": out}


def _write(folder: Path, game: dict, **how) -> Path:
    path = folder / f"{game['name']}.json"
    path.write_text(json.dumps(game, **how))
    return path


def test_long_texts_are_cut_between_words_and_no_piece_is_left_out(tmp_path: Path):
    text = " ".join(f"word{n}" for n in range(300))
    log = [{"day": 1, "kind": "say", "by": "Ada", "to": ["Bo"], "text": text} for _ in range(200)]
    log += [{"day": 1, "kind": "give", "by": "Bo", "to": "Ada", "what": "salt", "units": 150, "text": text}, {"day": 1, "kind": "give", "by": "Bo", "to": "the ground", "what": "salt", "units": 100, "text": "for Ada"}]
    log += [{"day": 1, "kind": "wrote", "by": "Ada", "number": 2, "text": text}, {"day": 2, "kind": "say", "by": "Ada", "to": "2 near", "text": text}]
    one, two = console.build_recorded_payload(_write(tmp_path, _history(log, days=2)))["frames"]
    assert one["comms_total"] == len(one["comms"]) == 202 and one["arcs_total"] == len(one["arcs"]) == 201
    pieces = [*[c for c in one["comms"] if c["kind"] in ("say", "wrote")], next(a for a in one["arcs"] if a["kind"] == "give"), one["writings"][0]["lines"][0]]
    assert len(pieces) == 203
    for c in pieces:
        assert c["cut"] is True and text.startswith(c["text"]) and text[len(c["text"])] == " "
    assert sum(len(c["text"]) for c in one["comms"]) <= console.DAY_WORDS
    down = next(c for c in one["comms"] if c["kind"] == "put down")
    assert down["text"] == "put 1 salt on the ground: for Ada" and "cut" not in down
    assert two["comms"][0]["text"] == text and "cut" not in two["comms"][0] and two["comms"][0]["to"] == "2 near"


def test_a_day_under_way_is_the_last_frame_and_says_so(tmp_path: Path):
    game = _history([{"day": 1, "kind": "say", "by": "Ada", "to": ["Bo"], "text": "one"}], days=1)
    assert [f["day"] for f in console.build_recorded_payload(_write(tmp_path, game))["frames"]] == [1]
    game["log"].append({"day": 2, "kind": "say", "by": "Bo", "to": ["Ada"], "text": "two"})
    frames = console.build_recorded_payload(_write(tmp_path, game))["frames"]
    assert [(f["day"], f.get("under_way", False), f["comms_total"]) for f in frames] == [(1, False, 1), (2, True, 1)]


def test_the_short_machine_rows_of_the_first_runs_can_be_read(tmp_path: Path):
    game = _history([{"day": 1, "kind": "program", "number": 1, "by": "Ada", "about": "a mill", "at": [2, 2], "code": "x"}], days=2)
    mornings = [e for e in game["log"] if e["kind"] == "day"]
    mornings[0]["programs"], mornings[1]["programs"] = {"1": [[2, 2], {"energy": 150}]}, {"1": [[2, 2], {}, 0.5, 1, None]}
    one, two = (f["machines"][0] for f in console.build_recorded_payload(_write(tmp_path, game))["frames"])
    assert (one["x"], one["energy"], one["strength"], one["locked"]) == (2, 1.5, 0, False) and (two["strength"], two["locked"]) == (0.5, True)


def test_who_is_not_born_yet_is_not_among_the_dead():
    data = console.build_recorded_payload(WHOLE / "written-1401.json")
    counts = [len(f["people"]) for f in data["frames"]]
    assert counts[0] == 50 and counts[-1] == 51 and data["frames"][0]["metrics"] == {**data["frames"][0]["metrics"], "start": 50, "living": 50}


# ---------------------------------------------------------------------- the ground
@pytest.mark.parametrize("path", HISTORIES, ids=lambda p: p.stem)
def test_the_ground_is_the_one_the_history_was_played_on(path: Path):
    game = json.loads(path.read_text())
    ground = console._recorded_terrain(game)
    at = {(s["x"], s["y"]): s["what"] for s in ground["sites"]}
    dug = [e for e in game["log"] if e["kind"] == "gather" and "at" in e and e.get("source") not in ("wind", "sun")]
    opened = {(tuple(e["at"]), e["what"]) for e in game["log"] if e["kind"] == "world_event" and e.get("what")}  # in a rift, later on
    assert ground["known"] and dug and all(at.get(tuple(e["at"])) == e["what"] or (tuple(e["at"]), e["what"]) in opened for e in dug)
    left = next((e for e in game["log"] if e["kind"] == "stores"), None)
    assert [s["most"] for s in ground["stores"]] == ([round(m / 100, 1) for m in left["most"]] if left else [])
    old = path.stem.startswith("grown")
    if path.stem.startswith("open"):
        assert ground["size"] == 139
        return
    assert ground["size"] == (20 if old else 28) and ("regions" not in ground if old else {r["what"] for r in ground["regions"]} == {"energy", "ore", "coal", "sand", "copper", "salt"})
    for region in ground.get("regions", []):
        assert 0 <= region["x"] < 28 and 0 <= region["y"] < 28 and 0 < region["places"] <= region["of"]


def test_a_ground_that_cannot_be_made_again_is_called_unknown(tmp_path: Path):
    game = _history([{"day": 1, "kind": "gather", "by": "Ada", "what": "salt", "got": 100, "at": [41, 7]}], days=1)
    ground = console.build_recorded_payload(_write(tmp_path, game))["terrain"]
    assert ground["known"] is False and ground["sites"] == ground["stores"] == [] and "regions" not in ground


# ---------------------------------------------------------------------- the demo
def test_the_demo_says_what_it_is_and_begins_only_when_asked(monkeypatch):
    eng = console.ConsoleEngine()
    try:
        assert not eng.has_demo()
        eng.set_play(False)
        assert not eng.has_demo()
        with pytest.raises(KeyError):
            eng.archive()
        snap = eng.snapshot()
        assert eng.has_demo() and snap["demo"] is True and snap["label"] == "Demo: moved by a script, not by models"
        assert not 1500 <= snap["seed"] <= 1703 and snap["terrain"]["size"] == 28
        assert {p["model"] for p in snap["people"]} == {"script"} == set(snap["metrics"]["by_model"])
        assert eng.start_live(people=200)["terrain"]["size"] == 57
        wide = eng.start_live(people=50, size=60)
        assert wide["terrain"]["size"] == 60 and wide["label"] == "Demo: moved by a script, not by models (map 60x60 instead of 28x28)"
        with pytest.raises(ValueError, match="no kind of world"):
            eng.start_live(world_kind="valley")
    finally:
        eng.close()


def test_the_demo_shows_all_words_and_gifts_of_two_days():
    eng = console.ConsoleEngine()
    try:
        eng.start_live(seed=9001)
        said = given = 0
        for _ in range(8):
            snap = eng.step_day()
            rows = [(i, e) for i, e in enumerate(eng.world.log) if e["day"] in (snap["day"] - 1, snap["day"])]
            words = [i for i, e in rows if e["kind"] in ("say", "wrote", "build")]
            gifts = [i for i, e in rows if e["kind"] == "give"]
            assert set(words) <= {c["i"] for c in snap["comms"]} and set(gifts) <= {a["i"] for a in snap["arcs"]}
            assert snap["comms_total"] == len(snap["comms"]) and snap["arcs_total"] == len(snap["arcs"])
            said, given = said + len(words), given + len(gifts)
        assert said and given
    finally:
        eng.close()


def test_a_recorded_machine_has_at_most_the_matter_that_is_said(tmp_path: Path):
    """The demo knows what rust has left of a machine. Its history does not, and must not say less than there is."""
    eng = console.ConsoleEngine()
    try:
        eng.start_live(seed=4242)
        for _ in range(15):
            eng.step_day()
        real = {m["id"]: m for m in eng.snapshot()["machines"]}
        frame = console.build_recorded_payload(_write(tmp_path, {**eng._live_game_dict_unlocked(), "name": "demo", "demo": False}))["frames"][-1]
        said = {m["id"]: m for m in frame["machines"]}
        assert said.keys() == real.keys() and frame["day"] == 15
        for n, m in real.items():
            assert m["matter_total"] <= said[n]["matter_total"] + 0.1 and (said[n]["strength"], said[n]["x"], said[n]["y"]) == (m["strength"], m["x"], m["y"])
        assert frame["metrics"]["living"] == eng.snapshot()["metrics"]["living"] and frame["metrics"]["hand_energy"] == eng.snapshot()["metrics"]["hand_energy"]
    finally:
        eng.close()


# ---------------------------------------------------------------------- the list of worlds
# ------------------------------------------------------------------ worlds in which machines walk and take orders
def _crews(folder: Path) -> tuple[dict, dict]:
    game = json.loads(crews_game())
    return game, console.build_recorded_payload(_write(folder, game))


def test_frames_show_machines_with_their_orders_and_what_they_did(tmp_path: Path):
    game, world = _crews(tmp_path)
    assert world["by_the_hour"] and world["about"] == "Crews: machines walk and take orders" and world["terrain"]["known"]
    mornings = {e["day"]: e for e in game["log"] if e["kind"] == "day"}
    ada, bo = list(game["minds"])[:2]
    for f in world["frames"]:
        after = mornings[f["day"] + 1]
        assert {m["id"]: [m["x"], m["y"]] for m in f["machines"]} == {int(n): v[0] for n, v in after["programs"].items()}
        assert f["metrics"]["machines_with_orders"] == sum("orders" in m for m in f["machines"]) and f["metrics"]["machines_in_trouble"] == sum("trouble" in m for m in f["machines"])
        assert not any(a["from"].startswith("program ") for a in f["arcs"])
        for m in (*f["machines"], *f["people"]):
            assert all(m.get(k, True) for k in ("boss", "orders", "trouble", "did")), "what does not apply is left out"
    first, last = world["frames"][0], world["frames"][-1]
    told = [e for e in game["log"] if e["kind"] == "orders" and e["by"] == ada]
    digger, _, porter, idle = ({m["name"]: m for m in first["machines"]}[e["to"][0]] for e in told[:4])
    assert digger["boss"] == ada and digger["orders"] == told[0]["text"] and digger["did"]["tiles"] > 3
    assert porter["did"]["gave"]["energy"] >= 1.5 and first["metrics"]["deliveries"] >= 3
    assert idle["trouble"].endswith("it cannot go by itself") and "tiles" not in idle.get("did", {})
    # The machine that a machine built belongs to the being whose orders the builder follows, and does what its model does.
    child = next(m for m in first["machines"] if "made_by" in m)
    assert (child["maker"], child["boss"], child["builders"], child["orders"], child["does"]) == (ada, ada, [ada], digger["orders"], digger["does"])
    assert "orders" not in next(m for m in last["machines"] if m["name"] == digger["name"]), "they were taken away on the last day"
    assert next(p for p in first["people"] if p["name"] == bo)["orders"].endswith("; work 1 hours")
    pieces = [c for f in world["frames"] for c in f["comms"]]
    assert {c["to"] for c in pieces if c["kind"] == "orders" and c["by"] == bo} == {"their own body"}
    assert next(c for c in pieces if c["i"] == game["log"].index(told[0]))["to"] == f"machine {digger['id']}"
    assert [c["text"] for c in pieces if c["kind"] == "broken"] == [f"machine {next(e['number'] for e in game['log'] if e['kind'] == 'broken')} fell to pieces"]
    assert all(c["hour"] <= 24 for c in pieces)


def test_old_worlds_have_no_keys_for_orders():
    world = console.build_recorded_payload(WHOLE / "free-live-shared-1600.json")
    assert not world["by_the_hour"] and "machine_tiles" not in world["frames"][-1]["metrics"]
    assert not any({"boss", "orders", "trouble", "did", "made_by", "cut"} & set(m) for f in world["frames"] for m in (*f["machines"], *f["people"]))


def test_several_machines_are_named_in_few_words():
    some = lambda *ns: [f"program {n}" for n in ns]
    assert console._machines(["self"]) == "their own body"
    assert console._machines(some(7)) == "machine 7"
    assert console._machines(some(7, 8)) == "machines 7 and 8"
    assert console._machines(some(12, 3, 4, 5, 20)) == "machines 3 to 5, 12 and 20"


def test_machines_of_the_same_design_do_the_same(tmp_path: Path):
    """The engineer judges each design once, and only the first machine of it has that in the log."""
    begun = [e for n in (1, 2, 3) for e in ({"day": 1, "kind": "program", "number": n, "by": "Ada", "at": [n, 1], "about": "A windmill", "code": ""}, {"day": 1, "kind": "build", "number": n, "by": "Ada", "what": "iron" if n < 3 else "clay", "units": 800, "strength": 1})]
    rated = {"day": 1, "kind": "rated", "number": 1, "text": "A windmill", "shares": {"iron": 100}, "does": {"wind": 0.7}, "why": ""}
    log = [begun[0], begun[1], rated, *begun[2:], {"day": 2, "kind": "day", "people": {"Ada": [[1, 1], 1, 100, 0]}, "programs": {str(n): [[n, 1], {}, 1, 0, None] for n in (1, 2, 3)}}]
    frame = console.build_recorded_payload(_write(tmp_path, {**_history([], days=1), "log": log}))["frames"][0]
    assert [m["does"] for m in frame["machines"]] == [{"wind": 0.7}, {"wind": 0.7}, {}]


def test_a_frame_with_hundreds_of_machines_stays_small(tmp_path: Path):
    """Each has long orders and a trouble. The page gets whole steps of them, and the archive has the rest."""
    steps = "; ".join(f"go to {k} {k}; work until 12 copper; give all copper to Ada" for k in range(8))
    ns = range(1, 501)
    log = [
        *({"day": 1, "kind": "program", "number": n, "by": "Ada", "at": [n % 28, 1], "about": f"a digger on legs, number {n}", "code": "", "hour": 1} for n in ns),
        {"day": 1, "kind": "orders", "by": "Ada", "to": [f"program {n}" for n in ns], "text": steps, "hour": 2},
        *({"day": 1, "kind": "gather", "by": f"program {n}", "what": "copper", "got": 212, "at": [n % 28, 1], "hour": 3, "till": 20, "times": 9, "by_orders": True} for n in ns),
        {"day": 1, "kind": "ways", "hour": 24, "ways": {f"program {n}": [[h, n % 28, h] for h in range(4)] for n in ns}, "stuck": [[n, "step 2, work until copper >= 12: there is nothing for it to work on here"] for n in ns]},
        {"day": 2, "kind": "day", "people": {"Ada": [[1, 1], 1, 100, 0]}, "programs": {str(n): [[n % 28, 3], {"copper": 212}, 1, 0, None] for n in ns}},
    ]
    path = _write(tmp_path, {**_history([], days=1), "log": log})
    frame = console.build_recorded_payload(path)["frames"][0]
    assert len(frame["machines"]) == 500 and frame["metrics"]["machine_tiles"] == 1500 and frame["metrics"]["deliveries"] == 0
    for m in frame["machines"]:
        assert m["cut"] and steps.startswith(m["orders"] + ";") and m["did"] == {"got": {"copper": 2.12}, "tiles": 3}
    assert len(json.dumps(frame)) < 500 * 600
    assert next(c for c in frame["comms"] if c["kind"] == "orders")["to"] == "machines 1 to 500"
    assert Archive(json.loads(path.read_text())).machine(500)["orders"][0]["text"] == steps


def test_a_demo_in_which_machines_walk():
    eng = console.ConsoleEngine()
    try:
        snap = eng.start_live(world_kind="crews")
        assert snap["label"] == console.DEMO_LABEL and snap["world_label"] == "Crews: machines walk and take orders" and snap["demo"]
        for _ in range(7):
            snap = eng.step_day()
        assert snap["error"] is None and snap["metrics"]["machines_with_orders"] and snap["metrics"]["machine_tiles"]
        walker = next(m for m in snap["machines"] if m.get("did", {}).get("tiles"))
        assert walker["boss"] == walker["maker"] and "go to" in walker["orders"]
        played = eng.archive().day(snap["day"] - 1)
        end = played["start"] | {who: way[-1][1:] for who, way in played["ways"].items()}
        assert all(end[p["name"]] == [p["x"], p["y"]] for p in snap["people"] if p["alive"])
        who = snap["people"][0]["name"]
        eng.possess(who, True)
        after = eng.intervene_act(who, {"do": "orders", "to": "self", "what": "", "units": 0, "text": "work 2 hours"})["snapshot"]
        assert next(p for p in after["people"] if p["name"] == who)["orders"] == "work 2 hours"
        assert eng.step_day()["day"] == snap["day"] + 1
    finally:
        eng.close()


def test_a_world_of_crews_is_called_by_its_name(shelves):
    whole, _ = shelves
    game = json.loads(crews_game())
    for name in ("crews-bare-free-live-shared-1801", "crews-sample-905"):  # the name its runner gives, and one that says nothing
        _write(whole, {**game, "name": name})
    assert {r["about"] for r in console.list_recordings() if r["name"].startswith("crews")} == {"Crews: machines walk and take orders"}
    assert set(console.WORLD_LABELS) == set(console.WORLD_CLASSES)


def _look(day: int) -> dict:
    return {"day": day, "kind": "look", "by": "Ada", "text": "a word with \"kind\":\"wrote\" in it"}


def _full(name: str, seed: int, *, days: int = 2, more: tuple = ("book", "wrote")) -> dict:
    return {**_history([_look(1), *[{"day": 1, "kind": k, "by": "Ada", "number": 1, "text": "x", "public": "x", "private": ""} for k in more]], days=days, name=name), "seed": seed}


@pytest.fixture
def shelves(tmp_path: Path, monkeypatch) -> tuple[Path, Path]:
    whole, runs = tmp_path / "whole", tmp_path / "runs"
    whole.mkdir()
    runs.mkdir()
    monkeypatch.setattr(console, "WHOLE_DIR", whole)
    monkeypatch.setattr(console.hr, "OUT", runs)
    return whole, runs


def _run(runs: Path, game: dict, *, minutes: float) -> Path:
    folder = runs / f"sandbox-{game['name']}"
    folder.mkdir()
    path = folder / "game.json"
    path.write_text(json.dumps(game, separators=(",", ":")))
    then = time.time() - 60 * minutes
    os.utime(path, (then, then))
    return path


def test_the_list_says_what_a_reader_needs_to_choose(shelves):
    whole, runs = shelves
    _write(whole, _full("free-live-shared-1600", 1600))
    _write(whole, _full("grown-1201-no-notes-from-41", 1201, days=4, more=()), separators=(",", ":"))
    _run(runs, _full("now", 7), minutes=5)
    _run(runs, _full("before", 8), minutes=25)
    _run(runs, _full("free-live-shared-1600", 1600), minutes=500)  # the same world as the committed one
    _run(runs, _full("live-shared-9", 9, days=3), minutes=1000)
    (runs / "sandbox-broken").mkdir()
    (runs / "sandbox-broken" / "game.json").write_text("{")
    rows = {r["id"]: r for r in console.list_recordings()}
    assert set(rows) == {"free-live-shared-1600", "grown-1201-no-notes-from-41", "live:sandbox-now", "live:sandbox-before", "live:sandbox-live-shared-9"}
    assert next(iter(rows)) == "live:sandbox-now"
    now, before, old, new = (rows[i] for i in ("live:sandbox-now", "live:sandbox-before", "grown-1201-no-notes-from-41", "free-live-shared-1600"))
    assert (now["label"], now["running"], now["source"]) == ("now (running)", True, "running")
    assert (before["label"], before["running"], before["source"]) == ("before (on this computer)", False, "local")
    assert (new["days"], new["beings"], new["models"], new["books"], new["pages"], new["running"]) == (2, 2, True, True, True, False)
    assert (old["days"], old["books"], old["pages"]) == (4, False, False)
    assert old["about"] == "World grown-1201 from day 41 on, with everybody's notes gone" and before["about"] is None
    assert "hours" in new["about"] and all({"id", "label", "name", "source", "size_mb", "path"} <= r.keys() for r in rows.values())


def test_the_list_reads_a_file_again_only_when_it_has_changed(shelves, monkeypatch):
    whole, _ = shelves
    path = _write(whole, _full("one", 1))
    read, real = [], console._summary
    monkeypatch.setattr(console, "_summary", lambda p: read.append(p) or real(p))
    assert [console.list_recordings()[0]["days"] for _ in range(3)] == [2, 2, 2] and len(read) == 1
    _write(whole, _full("one", 1, days=5))
    os.utime(path, (1, 1))
    assert console.list_recordings()[0]["days"] == 5 and len(read) == 2


def test_the_page_opens_on_a_world_that_models_played_and_wrote_in(shelves):
    whole, runs = shelves
    assert console.default_recording(console.list_recordings()) is None
    _run(runs, _full("now", 7), minutes=5)
    _write(whole, _full("newest", 3, more=()))
    assert console.default_recording(console.list_recordings()) == "newest"
    _write(whole, _full("written", 2))
    script = _full("script", 4)
    script["log"] = [e for e in script["log"] if e["kind"] != "look"]
    _write(whole, script)
    assert console.default_recording(console.list_recordings()) == "written"


def test_the_committed_worlds_are_listed_as_they_are():
    rows = {r["id"]: r for r in console.list_recordings() if r["source"] == "committed"}
    assert set(rows) == {p.stem for p in HISTORIES}
    for path in HISTORIES:
        game, row = json.loads(path.read_text()), rows[path.stem]
        kinds = {e["kind"] for e in game["log"]}
        assert row["days"] == sum(e["kind"] == "day" for e in game["log"]) and row["beings"] == 50 and row["about"]
        assert (row["models"], row["books"], row["pages"]) == ("look" in kinds, "book" in kinds, "wrote" in kinds)
    full = [r for r in rows.values() if r["models"] and r["books"] and r["pages"]]
    assert rows[console.default_recording(list(rows.values()))] in full


@pytest.mark.parametrize("wrong", ["../secret", "live:../x", "live:", "", ".hidden", "no-such-world", "live:sandbox-none"])
def test_an_id_cannot_lead_out_of_its_folder(shelves, wrong):
    whole, _ = shelves
    (whole.parent / "secret.json").write_text("{}")
    with pytest.raises(KeyError):
        console.recording_path(wrong)


# ---------------------------------------------------------------------- the server
@contextmanager
def _served():
    eng = console.ConsoleEngine()
    srv = ThreadingHTTPServer(("127.0.0.1", 0), console.make_handler(eng))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        yield eng, f"http://127.0.0.1:{srv.server_address[1]}"
    finally:
        srv.shutdown()
        srv.server_close()
        eng.close()


def test_a_world_is_compiled_once_and_sent_packed(shelves, monkeypatch):
    whole, _ = shelves
    path = _write(whole, _full("one", 1, days=30))
    made, real = [], console.build_recorded_payload
    monkeypatch.setattr(console, "build_recorded_payload", lambda p: made.append(p) or time.sleep(0.1) or real(p))
    with _served() as (eng, base):
        got: list[bytes] = []
        ask = [threading.Thread(target=lambda: got.append(_http_request(f"{base}/api/recording?id=one")[2])) for _ in range(4)]
        for t in ask:
            t.start()
        for t in ask:
            t.join()
        assert len(made) == 1 and len(got) == 4 and len(set(got)) == 1 and len(json.loads(got[0])["frames"]) == 30
        req = urllib.request.Request(f"{base}/api/recording?id=one", headers={"Accept-Encoding": "gzip"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            packed = resp.read()
            assert resp.headers["Content-Encoding"] == "gzip"
        assert gzip.decompress(packed) == got[0] and len(packed) < len(got[0]) / 3
        _write(whole, _full("one", 1, days=31))
        os.utime(path, (1, 1))
        assert len(json.loads(_http_request(f"{base}/api/recording?id=one")[2])["frames"]) == 31 and len(made) == 2
        assert json.loads(_http_request(f"{base}/api/scorecard?id=one")[2])["schema_version"] == "institutions_v2"
        listed = json.loads(_http_request(f"{base}/api/recordings")[2])
        assert listed["default"] == "one" and not eng.has_demo()


def test_every_fault_is_answered_in_json(shelves, monkeypatch):
    with _served() as (eng, base):
        for path, status in (("/api/nothing", 404), ("/api/recording?id=none", 404), ("/api/recording?id=tail", 404), ("/api/archive/agents", 404), ("/api/live/view?agent=Nobody", 404)):
            got, _, raw = _http_request(base + path)
            assert got == status and json.loads(raw)["error"]
        for path, body in (("/api/live/start", {"world_kind": "valley"}), ("/api/live/start", {"people": "many"}), ("/api/intervene/act", {}), ("/api/tail/start", {"path": "/etc/passwd"}), ("/api/tail/start", {"path": "../outside.json"}), ("/api/tail/start", {})):
            got, _, raw = _http_request(base + path, method="POST", body=body)
            assert got == 400 and json.loads(raw)["error"]
        monkeypatch.setattr(eng, "snapshot", lambda: 1 / 0)
        monkeypatch.setattr(console.traceback, "print_exc", lambda: None)
        got, _, raw = _http_request(f"{base}/api/live/state")
        assert got == 500 and "ZeroDivisionError" in json.loads(raw)["error"]


def test_a_demo_that_fails_stops_and_says_why(monkeypatch):
    monkeypatch.setattr(console.traceback, "print_exc", lambda: None)
    real = console._auto_actor_day
    eng = console.ConsoleEngine()
    q = eng.subscribe()
    try:
        monkeypatch.setattr(console, "_auto_actor_day", lambda *a: 1 / 0)
        eng.set_play(True, speed=20)
        heard = ""
        while "demo_error" not in heard:
            heard = q.get(timeout=3)
        snap = eng.snapshot()
        assert snap["playing"] is False and "ZeroDivisionError" in snap["error"] and "ZeroDivisionError" in heard
        monkeypatch.setattr(console, "_auto_actor_day", real)
        eng.set_play(True, speed=20)  # the thread is still there
        end = time.time() + 5
        while eng.snapshot()["day"] < 3 and time.time() < end:
            time.sleep(0.05)
        assert eng.snapshot()["day"] >= 3 and eng.snapshot()["error"] is None
    finally:
        eng.close()


def test_the_watcher_goes_on_after_a_fault_and_tells_it_once(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(console_events.traceback, "print_exc", lambda: None)
    game = tmp_path / "game.json"
    game.write_text("{")
    faults, seen = [], threading.Event()
    watcher = console_events.LiveRunTailer(game, lambda payload: seen.set(), poll_interval=0.05, on_error=faults.append)
    watcher.start()
    try:
        end = time.time() + 3
        while not faults and time.time() < end:
            time.sleep(0.02)
        time.sleep(0.3)
        assert len(faults) == 1 and watcher.is_running and not seen.is_set()
        game.write_text(json.dumps(_history([], days=1)))  # shorter or longer, older or newer: any change is taken up
        assert seen.wait(3) and len(faults) == 1
    finally:
        watcher.stop()


def test_a_page_that_does_not_read_gets_only_the_newest_of_each_kind():
    box = console.Mailbox()
    for n in range(1000):
        box.put("state", f"state {n}")
    box.put("tail", "tail 1")
    assert [box.get(0.1), box.get(0.1)] == ["state 999", "tail 1"]
    with pytest.raises(queue.Empty):
        box.get(0.01)


@pytest.mark.parametrize("asked,address", [([], "127.0.0.1"), (["--host", "0.0.0.0"], "0.0.0.0")])
def test_others_can_reach_the_server_only_when_asked(shelves, monkeypatch, capsys, asked, address):
    heard = []

    class Server:
        def __init__(self, where, handler):
            heard.append(where)

        def serve_forever(self):
            raise KeyboardInterrupt

        def server_close(self):
            pass

    monkeypatch.setattr(console, "ThreadingHTTPServer", Server)
    monkeypatch.setattr(sys, "argv", ["console", "--port", "8799", "--no-browser", *asked])
    console.main()
    assert heard == [(address, 8799)]
    assert ("everybody who reaches this address" in capsys.readouterr().out) == bool(asked)


def test_a_big_world_stays_small_enough_to_open(tmp_path: Path):
    """200 beings, 100 days, 100 words of 800 characters a day: 8 million characters."""
    names = tuple(f"B{n}" for n in range(200))
    log = [{"day": day, "kind": "say", "by": names[n], "to": [names[n + 1]], "text": "some words " * 73} for day in range(1, 101) for n in range(100)]
    path = _write(tmp_path, _history(log, days=100, minds=names))
    data = console.build_recorded_payload(path)
    words = [c for f in data["frames"] for c in f["comms"]]
    assert len(words) == 10_000 and sum(len(c["text"]) for c in words) <= console.ALL_WORDS and all(c["cut"] for c in words)
    assert len(json.dumps(data, separators=(",", ":"))) < 15e6


def test_radar_and_console_surface_ow3_institutional_primitives(tmp_path: Path):
    """Verify co_lock, sealed_design, vault_scroll, wire_clearing, and concentrated_payout end-to-end."""
    log = [
        {"day": 1, "kind": "program", "number": 7, "by": "Ada", "at": [4, 4], "about": "joint pump", "code": ""},
        {"day": 1, "kind": "build", "number": 7, "by": "Ada", "what": "iron", "units": 2400},
        {"day": 1, "kind": "build", "number": 7, "by": "Bea", "what": "copper", "units": 2400},
        {"day": 1, "kind": "co_lock", "number": 7, "by": "Ada", "partner": "Bea", "custodians": ["Ada", "Bea"]},
        {"day": 1, "kind": "sealed_design", "by": "Ada", "thing": "ada token", "sealed_by": "Ada"},
        {"day": 1, "kind": "writing handed", "by": "Bea", "number": 1, "to": "program 7"},
        {"day": 1, "kind": "take", "by": "Ada", "of": "program 7", "what": "energy", "units": 2200},
        {"day": 1, "kind": "give", "by": "program 7", "to": "Bea", "what": "energy", "units": 100},
        {"day": 1, "kind": "give", "by": "program 7", "to": "Bea", "what": "energy", "units": 176, "lost": 24},
        {"day": 2, "kind": "co_lock_transfer", "number": 7, "by": "Bea", "to": "Cam", "custodians": ["Ada", "Cam"]},
        {"day": 2, "kind": "writing handed", "by": "program 7", "number": 1, "to": "Cam"},
        {"day": 2, "kind": "writing handed", "by": "Cam", "number": 2, "to": "program 7"},
        {"day": 2, "kind": "writing destroyed", "by": "program 7", "number": 2},
    ]
    game = _history(log, days=2, minds=("Ada", "Bea", "Cam"))
    # Include program 7 in morning snapshots so build_recorded_payload emits the machine card
    for e in game["log"]:
        if e.get("kind") == "day":
            e["programs"] = {"7": [[4, 4], {"energy": 500}, 2, True]}
    path = _write(tmp_path, game)
    payload = console.build_recorded_payload(path)

    day1_kinds = {inc["kind"] for inc in payload["frames"][0]["incidents"]}
    assert {"co_lock", "sealed_design", "vault_scroll", "wire_clearing", "concentrated_payout"} <= day1_kinds
    m1 = next(m for m in payload["frames"][0]["machines"] if m["id"] == 7)
    assert m1["custodians"] == ["Ada", "Bea"]
    assert m1["held_writings"] == [1]
    assert payload["frames"][0]["metrics"]["sealed_designs"] == 1
    assert payload["frames"][0]["metrics"]["joint_locks"] == 1

    day2_kinds = {inc["kind"] for inc in payload["frames"][1]["incidents"]}
    assert {"co_lock_transfer", "vault_scroll"} <= day2_kinds
    m2 = next(m for m in payload["frames"][1]["machines"] if m["id"] == 7)
    assert m2["custodians"] == ["Ada", "Cam"]
    assert "held_writings" not in m2

    # Real Day-30 open-2101 record MUST flag Moment #002 (program 15 Isko concentrated payout)
    real_2101 = Path("outputs/native/whole/open-2101.json")
    if real_2101.exists():
        p2101 = console.build_recorded_payload(real_2101)
        conc = [inc for f in p2101["frames"] for inc in f["incidents"] if inc["kind"] == "concentrated_payout"]
        assert any(inc["target_id"] == 15 and "Isko" in inc["title"] for inc in conc)
