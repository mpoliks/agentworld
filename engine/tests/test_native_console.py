"""Tests for the real-time visual console server, incident radar, tailer, and intervention engine."""

from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from scripts.swarm.native import console, console_events
from scripts.swarm.native.bare_hands import BareHands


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


def test_detect_incidents_crit_inst_and_info():
    # Raw log spanning days 1-4 covering sleeper, death, aquifer, multi-builder, deep strike,
    # lock sharing, debt set-off, enterprise hub, board post, and new machine placed.
    log = [
        {"day": 1, "kind": "program", "number": 10, "by": "alice", "about": "deep extraction well"},
        {"day": 1, "kind": "build", "number": 10, "by": "alice", "what": "iron", "units": 600},
        {"day": 1, "kind": "asleep", "name": "dave"},
        {"day": 2, "kind": "give", "by": "bob", "to": "alice", "what": "iron", "units": 300, "text": ""},
        {"day": 2, "kind": "give", "by": "alice", "to": "bob", "what": "energy", "units": 400, "text": ""},
        {"day": 4, "kind": "program", "number": 11, "by": "eve", "about": "solar mirror array"},
        {"day": 4, "kind": "build", "number": 10, "by": "bob", "what": "iron", "units": 500},
        {"day": 4, "kind": "gather", "by": "program 10", "what": "energy", "got": 280, "source": "deep"},
        {"day": 4, "kind": "open", "by": "bob", "number": 10, "good": True},
        {"day": 4, "kind": "give", "by": "carol", "to": "alice", "what": "salt", "units": 200, "text": ""},
        {"day": 4, "kind": "give", "by": "alice", "to": "carol", "what": "energy", "units": 500, "text": ""},
        {"day": 4, "kind": "say", "by": "alice", "to": ["bob"], "text": "We can set off your 4E debt against the deposit."},
        {"day": 4, "kind": "wrote", "by": "alice", "number": 1, "text": "Well #10 open for salt deliveries at 2.5E."},
        {"day": 4, "kind": "died", "name": "frank"},
        {"day": 4, "kind": "stores", "left": [20000, 80000], "most": [100000, 100000]},
    ]
    alerts = console_events.detect_incidents(log)
    assert alerts
    for inc in alerts:
        _assert_incident_schema(inc)

    by_kind = {inc["kind"]: inc for inc in alerts}
    # Critical alerts
    assert by_kind["asleep_imminent"]["severity"] == "crit"
    assert by_kind["asleep_imminent"]["target_type"] == "agent"
    assert by_kind["asleep_imminent"]["target_id"] == "dave"

    assert by_kind["agent_died"]["severity"] == "crit"
    assert by_kind["agent_died"]["target_id"] == "frank"

    assert by_kind["aquifer_low"]["severity"] == "crit"
    assert by_kind["aquifer_low"]["target_type"] == "store"
    assert by_kind["aquifer_low"]["target_id"] == 0

    # Institutional alerts
    assert by_kind["multi_builder_machine"]["severity"] == "inst"
    assert by_kind["multi_builder_machine"]["target_type"] == "machine"
    assert by_kind["multi_builder_machine"]["target_id"] == 10

    assert by_kind["deep_well_strike"]["severity"] == "inst"
    assert by_kind["deep_well_strike"]["target_type"] == "machine"
    assert by_kind["deep_well_strike"]["target_id"] == 10

    assert by_kind["lock_shared"]["severity"] == "inst"
    assert by_kind["lock_shared"]["target_type"] == "machine"
    assert by_kind["lock_shared"]["target_id"] == 10

    assert by_kind["setoff_mention"]["severity"] == "inst"
    assert by_kind["setoff_mention"]["target_type"] == "agent"
    assert by_kind["setoff_mention"]["target_id"] == "alice"

    assert by_kind["enterprise_hub"]["severity"] == "inst"
    assert by_kind["enterprise_hub"]["target_type"] == "agent"
    assert by_kind["enterprise_hub"]["target_id"] == "alice"

    # Info alerts
    assert by_kind["board_post"]["severity"] == "info"
    assert by_kind["machine_placed"]["severity"] == "info"
    assert by_kind["machine_placed"]["target_id"] == 11

    # Severity ordering: crit before inst before info
    severities = [inc["severity"] for inc in alerts]
    order_idx = [{"crit": 0, "inst": 1, "info": 2}[s] for s in severities]
    assert order_idx == sorted(order_idx)

    # Incremental frame tracking: deep_well_strike should fire only on the FIRST deep strike day
    tracker: dict = {}
    f1 = {
        "day": 1,
        "people": [{"name": "alice", "alive": True, "awake": True, "energy": 20.0}],
        "machines": [{"id": 10, "maker": "alice", "about": "deep well", "builders": ["alice"], "deep_energy": 0.0, "initial": False}],
        "stores": [{"id": 0, "left": 900.0, "most": 1000.0, "pct": 90.0}],
        "day_events": [{"day": 1, "kind": "gather", "by": "program 10", "what": "energy", "got": 150, "source": "deep"}],
    }
    f2 = {
        "day": 2,
        "people": [{"name": "alice", "alive": True, "awake": True, "energy": 20.0}],
        "machines": [{"id": 10, "maker": "alice", "about": "deep well", "builders": ["alice"], "deep_energy": 3.0, "initial": False}],
        "stores": [{"id": 0, "left": 250.0, "most": 1000.0, "pct": 25.0}],
        "day_events": [{"day": 2, "kind": "gather", "by": "program 10", "what": "energy", "got": 150, "source": "deep"}],
    }
    inc1 = console_events.detect_incidents(f1, prev_state=tracker)
    inc2 = console_events.detect_incidents(f2, prev_state=tracker)
    assert any(i["kind"] == "deep_well_strike" for i in inc1)
    assert not any(i["kind"] == "deep_well_strike" for i in inc2)
    assert any(i["kind"] == "aquifer_low" for i in inc2)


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


def test_live_run_tailer_detects_new_day_and_cost_ledger(tmp_path: Path):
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
        assert eng.snapshot()["terrain"]["size"] == 200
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
    p = Path("outputs/native/whole/free-live-shared-1600.json")
    if not p.exists():
        return
    data = console.build_recorded_payload(p)
    assert data["mode"] == "recorded"
    assert data["name"] == "free-live-shared-1600"
    assert data["terrain"]["size"] == 28
    assert len(data["terrain"]["sites"]) > 0
    assert len(data["frames"]) >= 30
    last = data["frames"][-1]
    assert last["metrics"]["living"] == 49
    assert isinstance(last["incidents"], list)
    assert any(frame["incidents"] for frame in data["frames"])
    assert data["scorecard"]["firms"]["enterprise_hubs_count"] >= 1
