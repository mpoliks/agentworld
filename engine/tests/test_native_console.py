"""Tests for the real-time visual console server and intervention engine."""

from pathlib import Path

from scripts.swarm.native import console


def test_live_console_step_possess_and_interventions():
    eng = console.ConsoleEngine()
    try:
        snap0 = eng.snapshot()
        assert snap0["mode"] == "live"
        assert snap0["day"] == 1
        assert snap0["by_hand"] == 0.6
        assert len(snap0["people"]) == 50
        assert len(snap0["terrain"]["stores"]) == 2

        # Step 3 days with autonomous actors
        for _ in range(3):
            snap = eng.step_day()
        assert snap["day"] == 4
        assert snap["metrics"]["living"] > 0

        # Possess an awake agent and run real engine actions
        target = next(p["name"] for p in snap["people"] if p["awake"])
        pos_res = eng.possess(target, True)
        assert any(p["name"] == target and p["possessed"] for p in pos_res["snapshot"]["people"])
        assert "energy" in pos_res["view"].lower()

        say_res = eng.intervene_act(target, {"do": "say", "to": "all", "what": "", "units": 0, "text": "Hello from human seat"})
        assert isinstance(say_res["result"], str)
        write_res = eng.intervene_act(target, {"do": "write", "to": "new", "what": "", "units": 0, "text": "Human market board"})
        assert "writing" in write_res["result"].lower() or "wrote" in write_res["result"].lower() or "board" in write_res["result"].lower() or "lines" in write_res["result"].lower() or len(write_res["snapshot"]["writings"]) >= 1

        # World-level interventions
        bh = eng.intervene_world("set_by_hand", {"by_hand": 0.45})
        assert bh["snapshot"]["by_hand"] == 0.45

        gr = eng.intervene_world("energy_grant", {"target": target, "amount": 5.0})
        assert "adjusted energy" in gr["result"].lower()

        sh = eng.intervene_world("store_shock", {"store_id": 0, "delta_pct": -20.0})
        assert "store #0" in sh["result"].lower()

        wp = eng.intervene_world("world_post", {"text": "Aquifer alert"})
        assert "world notice" in wp["result"].lower()
        assert len(wp["snapshot"]["interventions"]) >= 7
    finally:
        eng._stop.set()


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
    assert data["scorecard"]["firms"]["enterprise_hubs_count"] >= 1
