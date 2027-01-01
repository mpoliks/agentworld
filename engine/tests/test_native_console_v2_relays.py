"""End-to-end WORLD LAB console, archive, and static export tests for Agentic Economy v2 relays and leaks."""

from __future__ import annotations

import json
import re
from pathlib import Path

from scripts.swarm.native import console, console_archive, console_page


def _synthetic_game(with_v2: bool = True) -> dict:
    relays_d1 = [
        {
            "id": 1,
            "x": 14,
            "y": 8,
            "need": {"iron": 400, "salt": 400},
            "store": {"iron": 200},
            "reward": 2400,
            "rotates_day": 10,
        },
        {
            "id": 2,
            "x": 4,
            "y": 16,
            "need": {"copper": 400, "wood": 400},
            "store": {},
            "reward": 2400,
            "rotates_day": 10,
        },
    ]
    relays_d2 = [
        {
            "id": 1,
            "x": 14,
            "y": 8,
            "need": {"iron": 400, "salt": 400},
            "store": {},
            "reward": 2400,
            "rotates_day": 10,
        },
        {
            "id": 2,
            "x": 4,
            "y": 16,
            "need": {"copper": 400, "wood": 400},
            "store": {"copper": 100},
            "reward": 2400,
            "rotates_day": 10,
        },
    ]

    log: list[dict] = [
        {
            "kind": "day",
            "day": 1,
            "people": {"Mirt": [[14, 8], True, 1800], "Orla": [[4, 16], True, 1500]},
            "programs": {},
            **({"relays": relays_d1} if with_v2 else {}),
        },
        {"kind": "gather", "day": 1, "hour": 8.0, "by": "Mirt", "at": [14, 8], "what": "salt", "got": 400},
    ]
    if with_v2:
        log.append(
            {
                "kind": "relay",
                "day": 1,
                "hour": 14.5,
                "id": 1,
                "at": [14, 8],
                "by": "Mirt",
                "need": {"iron": 400, "salt": 400},
                "reward": 2400,
                "brought": {"Orla": {"iron": 400}, "Mirt": {"salt": 400}},
            }
        )
        log.append({"kind": "leak", "day": 1, "beings": 320, "machines": 1450, "ground": 50})

    log.append(
        {
            "kind": "day",
            "day": 2,
            "people": {"Mirt": [[14, 8], True, 3880], "Orla": [[4, 16], True, 1400]},
            "programs": {},
            **({"relays": relays_d2} if with_v2 else {}),
        }
    )

    game = {
        "name": "v2-relay-synth" if with_v2 else "v1-synth",
        "seed": 1752,
        "size": 20,
        "minds": {"Mirt": "gptoss120b", "Orla": "qwen35"},
        "sites": {"14,8": {"what": "salt", "rich": 2.0}, "4,16": {"what": "copper", "rich": 2.0}},
        "log": log,
    }
    if with_v2:
        game["think_scale"] = 0.25
    return game


def test_console_payload_and_archive_expose_v2_relays_and_leaks(tmp_path: Path):
    game = _synthetic_game(with_v2=True)
    path = tmp_path / "v2-relay-synth.json"
    path.write_text(json.dumps(game))

    payload = console.build_recorded_payload(path)
    assert payload["think_scale"] == 0.25
    assert len(payload["frames"]) == 1

    day1 = payload["frames"][0]
    assert "relays" in day1 and len(day1["relays"]) == 2
    r1, r2 = day1["relays"]
    assert r1 == {
        "id": 1,
        "x": 14,
        "y": 8,
        "need": {"iron": 4.0, "salt": 4.0},
        "store": {},
        "reward": 24.0,
        "rotates_day": 10,
    }
    assert r2["store"] == {"copper": 1.0}
    assert day1["metrics"]["energy_leaked"] == 18.2
    assert day1["metrics"]["relays_completed"] == 1

    relay_comms = [c for c in day1["comms"] if c["kind"] == "relay"]
    assert len(relay_comms) == 1
    assert relay_comms[0]["by"] == "Mirt"
    assert relay_comms[0]["id"] == 1
    assert relay_comms[0]["reward"] == 24.0
    assert relay_comms[0]["at"] == [14, 8]

    # Archive day endpoint exposes structured relay act for live feed + 3D pulse VFX
    arch = console_archive.Archive(game)
    day_acts = arch.day(1)["acts"]
    relay_acts = [a for a in day_acts if a["kind"] == "relay"]
    assert len(relay_acts) == 1
    act = relay_acts[0]
    assert act["by"] == "Mirt"
    assert act["id"] == 1
    assert act["at"] == [14, 8]
    assert act["reward"] == 24.0
    assert act["need"] == {"iron": 4.0, "salt": 4.0}
    assert act["brought"] == {"Orla": {"iron": 4.0}, "Mirt": {"salt": 4.0}}
    assert act["hour"] == 14.5


def test_v1_recording_omits_v2_fields_cleanly(tmp_path: Path):
    game = _synthetic_game(with_v2=False)
    path = tmp_path / "v1-synth.json"
    path.write_text(json.dumps(game))

    payload = console.build_recorded_payload(path)
    assert "think_scale" not in payload
    day1 = payload["frames"][0]
    assert "relays" not in day1
    assert "energy_leaked" not in day1["metrics"]
    assert "relays_completed" not in day1["metrics"]


def test_static_export_preserves_v2_relays_and_passes_hygiene(tmp_path: Path):
    game = _synthetic_game(with_v2=True)
    path = tmp_path / "v2-relay-synth.json"
    path.write_text(json.dumps(game))
    out = tmp_path / "site"

    console_page.build(out, [(path, "V2 Relay Test")], "World Lab")

    rec = json.loads((out / "data" / "v2-relay-synth" / "recording.json").read_text())
    assert rec["think_scale"] == 0.25
    assert rec["frames"][0]["relays"][0]["reward"] == 24.0

    days = json.loads((out / "data" / "v2-relay-synth" / "days.json").read_text())
    assert any(a["kind"] == "relay" and a["id"] == 1 for a in days["1"]["acts"])

    for f in (out / "data").rglob("*.json"):
        assert not re.search(r'"(cost|think|reasoning|cost_ledger|provider)":', f.read_text()), f.name
    assert not re.search(r"['\"`(]/world_lab/", (out / "index.html").read_text())


def test_console_recognizes_relays_run_names_and_real_relays_engine(tmp_path: Path):
    from scripts.swarm.native.relays import RelaysGround
    from scripts.swarm.native.sandbox import E

    assert "Relays:" in (console._about("relays-crews-bare-free-live-shared-1752") or "")
    think25 = console._about("relays-crews-bare-free-live-shared-1752-think25") or ""
    assert "Relays:" in think25 and "25%" in think25

    w = RelaysGround(801, people=12)
    r = w.relays[1]
    need = dict(r.need)
    names = list(w.people)[:2]
    a, b = w.people[names[0]], w.people[names[1]]
    a.at = b.at = r.at
    items = list(need.items())
    w.bring(a, items[0][0], items[0][1])
    w.bring(b, items[1][0], items[1][1])
    w.act(a.name, {"do": "give", "to": r.name, "what": items[0][0], "units": items[0][1] / 100, "text": ""})
    w.act(b.name, {"do": "give", "to": r.name, "what": items[1][0], "units": items[1][1] / 100, "text": ""})
    w.bring(a, E, 2000)
    w.end_day()
    w.end_day()

    game = {
        "name": "relays-crews-bare-free-live-shared-801-think25",
        "seed": 801,
        "size": w.size,
        "think_scale": 0.25,
        "minds": {p.name: "script" for p in w.people.values()},
        "sites": {f"{at[0]},{at[1]}": {"what": s["what"], "rich": 1.0} for at, s in w.sites.items()},
        "log": w.log,
    }
    path = tmp_path / "relays-crews-bare-free-live-shared-801-think25.json"
    path.write_text(json.dumps(game))

    payload = console.build_recorded_payload(path)
    assert "Relays:" in (payload["about"] or "") and "25%" in (payload["about"] or "")
    assert payload["think_scale"] == 0.25
    assert payload["frames"][0]["relays"]
    assert payload["frames"][0]["metrics"]["relays_completed"] == 1
    assert payload["frames"][0]["metrics"]["energy_leaked"] > 0
    relay_acts = [act for act in console_archive.Archive(game).day(1)["acts"] if act["kind"] == "relay"]
    assert len(relay_acts) == 1
    assert set(relay_acts[0]["brought"]) == {a.name, b.name}

