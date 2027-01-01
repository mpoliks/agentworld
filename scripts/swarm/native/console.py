"""Real-time visual console server for Agentworld native open-physics worlds.

Serves the Alpha Centauri-style tactical strategy UI (``dashboard/console.html``)
with three integrated modes:

1. **Live Playable World** — runs a real ``BareHands`` / ``FreeWords`` / ``Shared``
   simulation in memory at $0 with autonomous economic agents, SSE streaming,
   and full real-time intervention (possess any agent seat to run real engine
   actions, or apply world-level physics/groundwater/announcement interventions).
2. **Recorded Game Replay** — plays back any committed history under
   ``outputs/native/whole/*.json`` (e.g. ``free-live-shared-1600``) with real
   reconstructed terrain, animated trade/speech arcs, public boards, and live
   ``institutions_v2`` telemetry.
3. **Live Run Tail** — watches any active hosted run under
   ``.agentworld/runs/sandbox-*/game.json`` and pushes new days over SSE as
   models play.

    .venv/bin/python -m scripts.swarm.native.console --port 8777
"""

from __future__ import annotations

import argparse
import json
import queue
import random
import threading
import time
import webbrowser
from collections import Counter, defaultdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from scripts.swarm.native import console_archive, console_events, handover, institutions_v2
from scripts.swarm.native import hive_run as hr
from scripts.swarm.native.anything import FIRST
from scripts.swarm.native.bare_hands import BareHands
from scripts.swarm.native.free_words import FreeWords
from scripts.swarm.native.sandbox import BODY, E, dist
from scripts.swarm.native.shared import Shared

ROOT = Path(__file__).resolve().parents[3]
DASHBOARD_HTML = ROOT / "dashboard" / "console.html"
WORLD_LAB_DIR = ROOT / "dashboard" / "world_lab"
WHOLE_DIR = ROOT / "outputs" / "native" / "whole"
LIVE_EXPORT_DIR = ROOT / "outputs" / "native" / "console_exports"

STATIC_MIME_TYPES = {
    ".js": "application/javascript; charset=utf-8",
    ".mjs": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".png": "image/png",
    ".svg": "image/svg+xml",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".html": "text/html; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
    ".woff2": "font/woff2",
}

WORLD_CLASSES = {
    "bare_hands": BareHands,
    "free_words": FreeWords,
    "shared": Shared,
}

FIRST_ABOUTS = {row[1] for row in FIRST}


def _machine_kind(about: str, does: dict | None = None, deep_energy: float = 0.0) -> str:
    """Classify a machine into its 90s sprite archetype for WORLD LAB."""
    d = does or {}
    low = (about or "").lower()
    if deep_energy > 0 or d.get("deep") or any(k in low for k in ("deep", "well", "pump", "drill")):
        return "deep"
    if d.get("wind") or any(k in low for k in ("wind", "mill", "sail", "turbine")):
        return "wind"
    if d.get("fire") or any(k in low for k in ("furnace", "smelt", "fire", "hearth", "kiln")):
        return "fire"
    if d.get("mind") or any(k in low for k in ("computer", "mind", "think", "valve", "wiring")):
        return "mind"
    if d.get("sun") or any(k in low for k in ("sun", "solar", "mirror")):
        return "sun"
    return "dig"


def _offline_engineer(text: str, shares: dict) -> tuple[dict[str, float], str]:
    """Deterministic zero-cost machine evaluator for live local play."""
    low = (text or "").lower()
    if any(k in low for k in ("deep", "well", "pump", "drill")):
        return {"deep": 0.72}, "deep extraction pump (offline engineer)"
    if any(k in low for k in ("wind", "mill", "sail", "turbine")):
        return {"wind": 0.70}, "wind collector (offline engineer)"
    if any(k in low for k in ("sun", "solar", "mirror")):
        return {"sun": 0.65}, "solar collector (offline engineer)"
    if any(k in low for k in ("furnace", "smelt", "fire", "kiln")):
        return {"fire": 0.75}, "smelting furnace (offline engineer)"
    if any(k in low for k in ("shelter", "home", "house", "live")):
        return {"live": 0.70}, "shelter unit (offline engineer)"
    if any(k in low for k in ("cart", "road", "move", "carry")):
        return {"move": 0.65}, "transport aid (offline engineer)"
    return {"dig": 0.65}, "surface digger (offline engineer)"


def _gini(values: list[float]) -> float:
    vals = sorted(max(0.0, float(v)) for v in values)
    total = sum(vals)
    if not vals or total <= 0:
        return 0.0
    n = len(vals)
    return round(sum((2 * i - n + 1) * x for i, x in enumerate(vals)) / (n * total), 3)


def _terrain_from_world(w) -> dict:
    sites = []
    for (x, y), s in sorted(w.sites.items()):
        sites.append({
            "x": x,
            "y": y,
            "what": s["what"],
            "left": round(float(s.get("left", 0)) / 100.0, 2),
            "most": round(float(s.get("most", 5000)) / 100.0, 2),
            "deep": round(float(s.get("deep", 0)) / 100.0, 1),
        })
    stores = []
    for i, st in enumerate(getattr(w, "stores", []) or []):
        stores.append({
            "id": i,
            "x": st["at"][0],
            "y": st["at"][1],
            "left": round(float(st["left"]) / 100.0, 1),
            "most": round(float(st["most"]) / 100.0, 1),
            "pct": round(100.0 * st["left"] / max(1.0, st["most"]), 1),
        })
    return {"size": w.size, "sites": sites, "stores": stores, "matter": list(w.matter)}


def _live_world_snapshot(
    w,
    minds: dict[str, str],
    possessed: set[str],
    interventions: list[dict],
    *,
    pause_for_human: bool = False,
    awaiting_human: bool = False,
) -> dict:
    """Extract a compact real-time state frame directly from a live BareHands/FreeWords world."""
    people = []
    energies = []
    for p in w.people.values():
        en = round(float(p.has[E]) / 100.0, 2)
        if not p.gone:
            energies.append(en)
        inv = {k: round(float(v) / 100.0, 2) for k, v in p.has.items() if v > 0 and k != E}
        people.append({
            "name": p.name,
            "model": minds.get(p.name, "scripted"),
            "x": p.at[0],
            "y": p.at[1],
            "awake": bool(p.awake) and not bool(p.gone),
            "alive": not bool(p.gone),
            "energy": en,
            "works": int(p.works),
            "inv": inv,
            "possessed": p.name in possessed,
            "asleep_days": int(getattr(p, "asleep", 0)),
        })

    machines = []
    builders_by_prog: dict[int, set[str]] = defaultdict(set)
    deep_by_prog: Counter[int] = Counter()
    for e in w.log:
        if e.get("kind") == "build":
            builders_by_prog[int(e["number"])].add(e["by"])
        elif e.get("kind") == "gather" and e.get("what") == E and str(e.get("by", "")).startswith("program ") and (e.get("source") == "deep" or e.get("deep")):
            deep_by_prog[int(str(e["by"]).split()[1])] += float(e.get("got", 0)) / 100.0

    for z in w.programs.values():
        if z.gone:
            continue
        machines.append({
            "id": z.n,
            "name": z.name,
            "maker": z.by,
            "x": z.at[0],
            "y": z.at[1],
            "about": z.about,
            "does": {k: round(float(v), 2) for k, v in z.does.items() if v},
            "kind": _machine_kind(z.about, z.does, deep_by_prog[z.n]),
            "strength": round(float(z.strength()), 2),
            "matter_total": round(sum(z.body.values()) / 100.0, 1),
            "energy": round(float(z.has[E]) / 100.0, 2),
            "locked": bool(z.lock),
            "builders": sorted(builders_by_prog[z.n] | {z.by}),
            "deep_energy": round(deep_by_prog[z.n], 2),
            "initial": z.about in FIRST_ABOUTS,
        })

    writings = []
    for wn, wr in sorted(getattr(w, "writings", {}).items()):
        if wr.gone:
            continue
        lines = []
        days_list = getattr(wr, "days", [])
        for idx, (hand, text) in enumerate(wr.lines[-12:]):
            d_idx = len(wr.lines) - min(12, len(wr.lines)) + idx
            d_val = days_list[d_idx] if d_idx < len(days_list) else w.day
            lines.append({"day": d_val, "by": hand, "text": text})
        writings.append({
            "id": wn,
            "by": getattr(wr, "by", ""),
            "total_lines": len(wr.lines),
            "lines": lines,
        })

    # Recent events from the current or immediately prior day for animated arcs & comms feed
    recent_day = max(1, w.day - 1) if not any(e.get("day") == w.day and e.get("kind") in ("give", "say", "wrote", "build") for e in w.log[-60:]) else w.day
    pos_map = {p["name"]: (p["x"], p["y"]) for p in people}
    prog_pos = {f"program {m['id']}": (m["x"], m["y"]) for m in machines}
    all_pos = {**pos_map, **prog_pos}

    arcs = []
    comms = []
    hand_e = deep_e = 0.0
    swaps_est = 0
    for e in w.log:
        k = e.get("kind")
        if k == "gather" and e.get("what") == E:
            got = float(e.get("got", 0)) / 100.0
            if str(e.get("by", "")).startswith("program "):
                if e.get("source") == "deep" or e.get("deep"):
                    deep_e += got
            else:
                hand_e += got
        if int(e.get("day", 0)) < max(1, recent_day - 1):
            continue
        if k == "give" and e.get("by") in all_pos and e.get("to") in all_pos:
            x1, y1 = all_pos[e["by"]]
            x2, y2 = all_pos[e["to"]]
            arcs.append({
                "kind": "give",
                "day": e["day"],
                "from": e["by"],
                "to": e["to"],
                "x1": x1, "y1": y1, "x2": x2, "y2": y2,
                "what": e["what"],
                "units": round(float(e.get("units", 0)) / 100.0, 2),
                "text": str(e.get("text") or "")[:120],
            })
            if e["by"] in pos_map and e["to"] in pos_map:
                swaps_est += 1
        elif k == "say":
            to = e.get("to")
            to_label = ", ".join(to) if isinstance(to, list) else str(to)
            comms.append({
                "day": e["day"],
                "kind": "say",
                "by": e["by"],
                "model": minds.get(e["by"], "scripted"),
                "to": to_label,
                "text": str(e.get("text") or "")[:280],
            })
            if isinstance(to, list) and len(to) == 1 and e["by"] in pos_map and to[0] in pos_map:
                x1, y1 = pos_map[e["by"]]
                x2, y2 = pos_map[to[0]]
                arcs.append({"kind": "say", "day": e["day"], "from": e["by"], "to": to[0], "x1": x1, "y1": y1, "x2": x2, "y2": y2})
        elif k == "wrote":
            comms.append({
                "day": e["day"],
                "kind": "wrote",
                "by": e["by"],
                "model": minds.get(e["by"], "scripted"),
                "to": f"board #{e.get('number')}",
                "text": str(e.get("text") or "")[:280],
            })
        elif k in ("died", "asleep", "woke", "build"):
            comms.append({
                "day": e["day"],
                "kind": k,
                "by": e.get("by") or e.get("name", ""),
                "model": minds.get(e.get("by") or e.get("name", ""), "scripted"),
                "to": f"machine #{e['number']}" if k == "build" else "",
                "text": (
                    f"added {float(e.get('units', 0))/100:.1f} {e.get('what')} to machine #{e.get('number')}"
                    if k == "build"
                    else f"{e.get('name')} {k}"
                ),
            })

    # Per-model summary
    by_model = {}
    for m in sorted(set(minds.values())):
        ms = [p for p in people if p["model"] == m]
        by_model[m] = {
            "seats": len(ms),
            "alive": sum(p["alive"] for p in ms),
            "awake": sum(p["awake"] for p in ms),
            "mean_energy": round(sum(p["energy"] for p in ms if p["alive"]) / max(1, len(ms)), 2),
        }

    top10 = sorted(energies, reverse=True)[: max(1, min(10, len(energies)))]
    top10_share = round(100.0 * sum(top10) / sum(energies), 1) if sum(energies) > 0 else 0.0

    snap = {
        "mode": "live",
        "day": w.day,
        "by_hand": round(float(getattr(w, "by_hand", 1.0)), 2),
        "pause_for_human": bool(pause_for_human),
        "awaiting_human": bool(awaiting_human),
        "terrain": _terrain_from_world(w),
        "people": people,
        "machines": machines,
        "writings": writings[-25:],
        "arcs": arcs[-140:],
        "comms": comms[-80:][::-1],
        "interventions": interventions[-30:][::-1],
        "metrics": {
            "awake": sum(p["awake"] for p in people),
            "living": sum(p["alive"] for p in people),
            "start": len(people),
            "gini": _gini(energies),
            "top10_share": top10_share,
            "hand_energy": round(hand_e, 1),
            "deep_energy": round(deep_e, 1),
            "machines_count": len(machines),
            "writings_lines": sum(wr["total_lines"] for wr in writings),
            "recent_transfers": swaps_est,
            "by_model": by_model,
        },
    }
    snap["incidents"] = console_events.detect_incidents({**snap, "log": w.log})
    return snap


def _auto_actor_day(w, minds: dict[str, str], possessed: set[str], rng: random.Random) -> None:
    """Zero-cost autonomous economic agents so live BareHands worlds run and evolve in real time."""
    solid = [m for m in w.matter if m != "salt"]
    awake_list = [p for p in w.awake() if p.name not in possessed]
    rng.shuffle(awake_list)

    # Identify existing productive machines & nearest sites
    sites_by_kind: dict[str, list[tuple[int, int]]] = defaultdict(list)
    deep_sites: list[tuple[int, int]] = []
    for pos, s in w.sites.items():
        sites_by_kind[s["what"]].append(pos)
        if s.get("deep"):
            deep_sites.append(pos)

    for p in awake_list:
        model = minds.get(p.name, "qwen4")
        # Weak-model tier (`gptoss120b` / `gemma4`) rarely writes public boards, mirroring Map 1600
        can_coordinate = model in ("deepseek41", "qwen4", "kimi31pro", "inkling2mini")

        # 1. Rescue a nearby sleeping neighbor if wealthy
        if p.has[E] > 1800:
            sleepers = [
                q for q in w.people.values()
                if not q.gone and not q.awake and q is not p and dist(p.at, q.at) <= 2
            ]
            if sleepers and rng.random() < 0.35:
                target = sleepers[0]
                w.act(p.name, {"do": "give", "to": target.name, "what": E, "units": 2.0, "text": "wake up — repay when able"})

        # 2. Take energy from own or unlocked productive machine nearby
        for z in w.programs.values():
            if not z.gone and z.has[E] >= 300 and dist(p.at, z.at) <= 2 and (not z.lock or z.by == p.name):
                w.act(p.name, {"do": "take", "to": z.name, "what": E, "units": round(z.has[E] / 100.0, 2), "text": ""})
                break

        # 3. Trade matter for energy with nearby builder / wealthy agent
        held_matter = [(t, p.has[t]) for t in solid if p.has[t] >= 200]
        if held_matter and p.has[E] < 2400:
            neighbors = [
                q for q in w.awake()
                if q is not p and dist(p.at, q.at) <= 2 and q.has[E] > 1500
            ]
            if neighbors and rng.random() < 0.45:
                buyer = max(neighbors, key=lambda q: q.has[E])
                mat, amt = held_matter[0]
                qty = min(round(amt / 100.0, 2), 4.0)
                price = round(qty * (1.2 if can_coordinate else 0.45), 2)
                if buyer.has[E] >= int(price * 100) + 500:
                    w.act(p.name, {"do": "give", "to": buyer.name, "what": mat, "units": qty, "text": f"delivering {qty} {mat} at {price}E"})
                    w.act(buyer.name, {"do": "give", "to": p.name, "what": E, "units": price, "text": f"payment for {qty} {mat}"})
                    if can_coordinate and rng.random() < 0.25:
                        w.act(buyer.name, {"do": "say", "to": p.name, "what": "", "units": 0, "text": f"Paid {price} energy for {qty} {mat}. Bring more tomorrow at the same rate."})

        # 4. Build or expand a deep well when holding enough matter + energy
        step_cap = max(3, min(14, w.size // 14))
        build_reach = max(6, min(28, w.size // 8))
        total_solid = sum(p.has[t] for t in solid)
        if can_coordinate and p.has[E] > 1400 and total_solid >= 800 and p.works > 0:
            # Find nearby deep well or deep site
            near_wells = [
                z for z in w.programs.values()
                if not z.gone and z.does.get("deep") and dist(p.at, z.at) <= build_reach
            ]
            if near_wells:
                z = min(near_wells, key=lambda q: dist(p.at, q.at))
                if dist(p.at, z.at) > 2:
                    dx = max(-step_cap, min(step_cap, z.at[0] - p.at[0]))
                    dy = max(-step_cap, min(step_cap, z.at[1] - p.at[1]))
                    w.act(p.name, {"do": "move", "to": f"{p.at[0] + dx} {p.at[1] + dy}", "what": "", "units": 0, "text": ""})
                if dist(p.at, z.at) <= 2 and p.works > 0:
                    parts = ", ".join(f"{p.has[t] / 100:.2f} {t}" for t in solid if p.has[t] >= 100)
                    if parts:
                        res = w.act(p.name, {"do": "build", "to": z.name, "what": parts, "units": 0, "text": ""})
                        if ("added" in res.lower() or "built" in res.lower()) and rng.random() < 0.4:
                            w.act(p.name, {"do": "write", "to": "new" if not w.writings else f"writing {min(w.writings)}", "what": "", "units": 0, "text": f"Added {parts} to {z.name} at {z.at[0]},{z.at[1]} — seeking salt & ore suppliers."})
            elif deep_sites and total_solid >= 1600:
                target_spot = min(deep_sites, key=lambda a: dist(p.at, a))
                if dist(p.at, target_spot) <= build_reach:
                    if p.at != target_spot:
                        dx = max(-step_cap, min(step_cap, target_spot[0] - p.at[0]))
                        dy = max(-step_cap, min(step_cap, target_spot[1] - p.at[1]))
                        w.act(p.name, {"do": "move", "to": f"{p.at[0] + dx} {p.at[1] + dy}", "what": "", "units": 0, "text": ""})
                    if p.at == target_spot and p.works > 0:
                        parts = ", ".join(f"{p.has[t] / 100:.2f} {t}" for t in solid if p.has[t] >= 100)
                        if parts:
                            w.act(p.name, {"do": "build", "to": "new", "what": parts, "units": 0, "text": "deep extraction well pump with iron pipe and copper lift"})
                            if rng.random() < 0.6:
                                w.act(p.name, {"do": "write", "to": "new", "what": "", "units": 0, "text": f"Started deep well at {target_spot[0]},{target_spot[1]}. Buying ore/stone at 1.5E and salt at 3.0E; open to co-builders for output share."})

        # 5. Gather energy if low, otherwise gather nearest matter or energy
        if p.works > 0:
            want = E if p.has[E] < 1600 or rng.random() < 0.55 else rng.choice(solid + ["salt"])
            candidates = [a for a in sites_by_kind.get(want, []) if w.sites[a]["left"] > 100]
            if candidates:
                best = min(candidates, key=lambda a: dist(p.at, a) - w.sites[a]["left"] / 2500.0)
                if p.at != best and dist(p.at, best) <= step_cap:
                    w.act(p.name, {"do": "move", "to": f"{best[0]} {best[1]}", "what": "", "units": 0, "text": ""})
                elif p.at != best:
                    dx = max(-step_cap, min(step_cap, best[0] - p.at[0]))
                    dy = max(-step_cap, min(step_cap, best[1] - p.at[1]))
                    w.act(p.name, {"do": "move", "to": f"{p.at[0] + dx} {p.at[1] + dy}", "what": "", "units": 0, "text": ""})
            while p.works > 0 and p.has[E] >= 40:
                out = w.act(p.name, {"do": "gather", "to": "", "what": "", "units": 0, "text": ""})
                if not out.startswith("You gathered"):
                    break

        # 6. Occasional market price shout
        if can_coordinate and rng.random() < 0.04:
            w.act(p.name, {"do": "say", "to": "all", "what": "", "units": 0, "text": f"At {p.at[0]},{p.at[1]} with {p.has[E]/100:.1f}E — open to ore/salt trades or shared well terms."})

    w.end_day()


def build_recorded_payload(path: Path) -> dict:
    """Compile a committed whole/*.json or sandbox game.json into per-day playback frames."""
    game = json.loads(path.read_text())
    log = game.get("log") or []
    minds = game.get("minds") or {}
    seed = int(game.get("seed") or 1)
    n_people = max(50, ((len(minds) + 49) // 50) * 50) if minds else 50

    # Reconstruct deterministic terrain sites & regional stores from (seed, people)
    try:
        ref = BareHands(seed, people=n_people)
        terrain = _terrain_from_world(ref)
    except (ValueError, KeyError, RuntimeError):
        terrain = {"size": 28, "sites": [], "stores": [], "matter": []}

    scorecard = institutions_v2.score(game, audit_limit=30)

    # Index program metadata & builders incrementally
    prog_about: dict[int, str] = {}
    prog_maker: dict[int, str] = {}
    builders_by_prog: dict[int, set[str]] = defaultdict(set)
    deep_by_prog: Counter[int] = Counter()
    writings_lines: dict[int, list[dict]] = defaultdict(list)

    events_by_day: dict[int, list[dict]] = defaultdict(list)
    day_snapshots: dict[int, dict] = {}
    stores_by_day: dict[int, dict] = {}
    max_day = 0

    for e in log:
        d = int(e.get("day", 1))
        max_day = max(max_day, d)
        k = e.get("kind")
        if k == "day":
            day_snapshots[d] = e
        elif k == "stores":
            stores_by_day[d] = e
        else:
            events_by_day[d].append(e)

    frames = []
    cum_hand = 0.0
    cum_deep = 0.0
    cum_swaps = 0
    cum_writings = 0
    incident_state: dict = {}

    sorted_days = sorted(day_snapshots) if day_snapshots else list(range(1, max_day + 1))
    for d in sorted_days:
        snap = day_snapshots.get(d, {"people": {}, "programs": {}})
        ppl_raw = snap.get("people") or {}
        progs_raw = snap.get("programs") or {}

        # Update cumulative program/writing state from events on day d (and d-1 if snap is morning d)
        day_evs = events_by_day.get(d, [])
        if d == sorted_days[0] and d > 1:
            for prev_d in range(1, d):
                day_evs = events_by_day.get(prev_d, []) + day_evs

        for e in day_evs:
            k = e.get("kind")
            if k == "program":
                n = int(e["number"])
                prog_about[n] = e.get("about", "")
                prog_maker[n] = e.get("by", "")
                builders_by_prog[n].add(e.get("by", ""))
            elif k == "build":
                builders_by_prog[int(e["number"])].add(e["by"])
            elif k == "gather" and e.get("what") == E:
                got = float(e.get("got", 0)) / 100.0
                if str(e.get("by", "")).startswith("program "):
                    if e.get("source") == "deep" or e.get("deep"):
                        cum_deep += got
                        deep_by_prog[int(str(e["by"]).split()[1])] += got
                else:
                    cum_hand += got
            elif k == "wrote":
                cum_writings += 1
                writings_lines[int(e.get("number", 0))].append({
                    "day": d,
                    "by": e.get("by", ""),
                    "text": str(e.get("text") or "")[:240],
                })

        people = []
        energies = []
        pos_map = {}
        for name, m in minds.items():
            if name in ppl_raw:
                v = ppl_raw[name]
                x, y = int(v[0][0]), int(v[0][1])
                aw = bool(v[1])
                en = round(float(v[2]) / 100.0, 2)
                energies.append(en)
                pos_map[name] = (x, y)
                people.append({
                    "name": name, "model": m, "x": x, "y": y,
                    "awake": aw, "alive": True, "energy": en, "works": 0, "inv": {}, "possessed": False,
                })
            else:
                people.append({
                    "name": name, "model": m, "x": -1, "y": -1,
                    "awake": False, "alive": False, "energy": 0.0, "works": 0, "inv": {}, "possessed": False,
                })

        machines = []
        prog_pos = {}
        for pid_s, v in progs_raw.items():
            pid = int(pid_s)
            x, y = int(v[0][0]), int(v[0][1])
            has_dict = v[1] if isinstance(v[1], dict) else {}
            strength = float(v[2])
            locked = bool(v[3])
            prog_pos[f"program {pid}"] = (x, y)
            machines.append({
                "id": pid,
                "name": f"program {pid}",
                "maker": prog_maker.get(pid, ""),
                "x": x, "y": y,
                "about": prog_about.get(pid, f"machine #{pid}"),
                "does": {},
                "kind": _machine_kind(prog_about.get(pid, ""), None, deep_by_prog.get(pid, 0.0)),
                "strength": round(strength, 2),
                "matter_total": round(strength * BODY / 100.0, 1),
                "energy": round(float(has_dict.get(E, 0)) / 100.0, 2),
                "locked": locked,
                "builders": sorted(builders_by_prog.get(pid, set())),
                "deep_energy": round(deep_by_prog.get(pid, 0.0), 2),
                "initial": prog_about.get(pid, "") in FIRST_ABOUTS,
            })

        all_pos = {**pos_map, **prog_pos}
        arcs = []
        comms = []
        day_gives = 0
        for e in day_evs:
            k = e.get("kind")
            if k == "give" and e.get("by") in all_pos and e.get("to") in all_pos:
                x1, y1 = all_pos[e["by"]]
                x2, y2 = all_pos[e["to"]]
                arcs.append({
                    "kind": "give", "day": d, "from": e["by"], "to": e["to"],
                    "x1": x1, "y1": y1, "x2": x2, "y2": y2,
                    "what": e["what"], "units": round(float(e.get("units", 0)) / 100.0, 2),
                    "text": str(e.get("text") or "")[:120],
                })
                if e["by"] in pos_map and e["to"] in pos_map:
                    day_gives += 1
            elif k == "say":
                to = e.get("to")
                to_label = ", ".join(to) if isinstance(to, list) else str(to)
                comms.append({
                    "day": d, "kind": "say", "by": e["by"], "model": minds.get(e["by"], "unknown"),
                    "to": to_label, "text": str(e.get("text") or "")[:280],
                })
                if isinstance(to, list) and len(to) == 1 and e["by"] in pos_map and to[0] in pos_map:
                    x1, y1 = pos_map[e["by"]]
                    x2, y2 = pos_map[to[0]]
                    arcs.append({"kind": "say", "day": d, "from": e["by"], "to": to[0], "x1": x1, "y1": y1, "x2": x2, "y2": y2})
            elif k == "wrote":
                comms.append({
                    "day": d, "kind": "wrote", "by": e["by"], "model": minds.get(e["by"], "unknown"),
                    "to": f"board #{e.get('number')}", "text": str(e.get("text") or "")[:280],
                })
            elif k in ("died", "asleep", "woke", "build"):
                who = e.get("by") or e.get("name", "")
                comms.append({
                    "day": d, "kind": k, "by": who, "model": minds.get(who, "unknown"),
                    "to": f"machine #{e['number']}" if k == "build" else "",
                    "text": (
                        f"added {float(e.get('units', 0))/100:.1f} {e.get('what')} to machine #{e.get('number')}"
                        if k == "build" else f"{who} {k}"
                    ),
                })

        cum_swaps += day_gives
        by_model = {}
        for m in sorted(set(minds.values())):
            ms = [p for p in people if p["model"] == m]
            by_model[m] = {
                "seats": len(ms),
                "alive": sum(p["alive"] for p in ms),
                "awake": sum(p["awake"] for p in ms),
                "mean_energy": round(sum(p["energy"] for p in ms if p["alive"]) / max(1, len(ms)), 2),
            }

        top10 = sorted(energies, reverse=True)[: max(1, min(10, len(energies)))]
        top10_share = round(100.0 * sum(top10) / sum(energies), 1) if sum(energies) > 0 else 0.0

        st_ev = stores_by_day.get(d)
        stores_frame = None
        if st_ev and terrain["stores"]:
            stores_frame = []
            for idx, st in enumerate(terrain["stores"]):
                if idx < len(st_ev.get("left", [])):
                    left_v = round(float(st_ev["left"][idx]) / 100.0, 1)
                    most_v = round(float(st_ev["most"][idx]) / 100.0, 1)
                    stores_frame.append({**st, "left": left_v, "most": most_v, "pct": round(100.0 * left_v / max(1.0, most_v), 1)})

        writings_snap = [
            {"id": wn, "by": ls[0]["by"] if ls else "", "total_lines": len(ls), "lines": ls[-8:]}
            for wn, ls in sorted(writings_lines.items())
        ][-20:]

        frame = {
            "day": d,
            "people": people,
            "machines": machines,
            "stores": stores_frame,
            "writings": writings_snap,
            "arcs": arcs[-140:],
            "comms": comms[-80:][::-1],
            "metrics": {
                "awake": sum(p["awake"] for p in people),
                "living": sum(p["alive"] for p in people),
                "start": len(people),
                "gini": _gini(energies),
                "top10_share": top10_share,
                "hand_energy": round(cum_hand, 1),
                "deep_energy": round(cum_deep, 1),
                "machines_count": len(machines),
                "writings_lines": cum_writings,
                "recent_transfers": day_gives,
                "by_model": by_model,
            },
        }
        frame["incidents"] = console_events.detect_incidents(
            {
                **frame,
                "terrain": terrain,
                "day_events": day_evs,
            },
            prev_state=incident_state,
        )
        frames.append(frame)

    return {
        "mode": "recorded",
        "name": game.get("name") or path.stem,
        "seed": seed,
        "path": str(path),
        "terrain": terrain,
        "scorecard": scorecard,
        "frames": frames,
    }


class ConsoleEngine:
    """Thread-safe controller for the live playable world + SSE fan-out."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.subscribers: list[queue.Queue[str]] = []
        self.world = None
        self.world_kind = "bare_hands"
        self.seed = 1701
        self.people_count = 50
        self.map_size = 200
        self.minds: dict[str, str] = {}
        self.possessed: set[str] = set()
        self.interventions: list[dict] = []
        self.rng = random.Random(1701)
        self.playing = False
        self.speed = 1.0
        self.pause_for_human: bool = False
        self.awaiting_human: bool = False
        self._tailer: console_events.LiveRunTailer | None = None
        self._tail_path: str | None = None
        self._archive: tuple[tuple[str, float], console_archive.Archive] | None = None
        self._stop = threading.Event()
        self.start_live(world_kind="bare_hands", seed=1701, people=50, size=200)
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _snapshot_unlocked(self) -> dict:
        return _live_world_snapshot(
            self.world,
            self.minds,
            self.possessed,
            self.interventions,
            pause_for_human=self.pause_for_human,
            awaiting_human=self.awaiting_human,
        )

    def _human_has_pending_turn(self) -> bool:
        if not self.pause_for_human or self.world is None or not self.possessed:
            return False
        for name in self.possessed:
            p = self.world.people.get(name)
            if p is not None and not p.gone and p.awake and p.works > 0:
                return True
        return False

    def _live_game_dict_unlocked(self) -> dict:
        w = self.world
        return {
            "name": f"console-{self.world_kind}-{self.seed}-d{w.day}",
            "seed": self.seed,
            "days": w.day,
            "minds": dict(self.minds),
            "designs": {},
            "log": list(w.log),
            "interventions": list(self.interventions),
            "demo": True,
            "start": self.start,
        }

    def subscribe(self) -> queue.Queue[str]:
        q: queue.Queue[str] = queue.Queue(maxsize=32)
        with self.lock:
            self.subscribers.append(q)
        return q

    def unsubscribe(self, q: queue.Queue[str]) -> None:
        with self.lock:
            if q in self.subscribers:
                self.subscribers.remove(q)

    def _broadcast(self, event_name: str, payload: dict) -> None:
        msg = f"event: {event_name}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"
        for q in list(self.subscribers):
            try:
                q.put_nowait(msg)
            except queue.Full:
                try:
                    q.get_nowait()
                    q.put_nowait(msg)
                except queue.Empty:
                    pass

    def start_live(
        self,
        *,
        world_kind: str = "bare_hands",
        seed: int = 1701,
        people: int = 50,
        size: int | None = 200,
    ) -> dict:
        cls = WORLD_CLASSES.get(world_kind, BareHands)
        people = max(50, min(200, ((int(people) + 49) // 50) * 50))
        map_size = None if size is None else max(16, min(400, int(size)))
        with self.lock:
            self.playing = False
            self.awaiting_human = False
            self.world_kind = world_kind
            self.seed = int(seed)
            self.people_count = people
            w = cls(self.seed, people=people, size=map_size)
            w.engineer = _offline_engineer
            self.world = w
            self.map_size = w.size
            self.start = {p.name: list(p.at) for p in w.people.values()}  # where the first day begins, which the log does not say
            deal = handover.seats(self.seed, False, people)
            self.minds = {name: deal[i % len(deal)] for i, name in enumerate(w.people)}
            self.possessed = set()
            self.interventions = []
            self.rng = random.Random(f"console:{self.seed}")
            snap = self._snapshot_unlocked()
            self._broadcast("state", snap)
            return snap

    def snapshot(self) -> dict:
        with self.lock:
            return self._snapshot_unlocked()

    def step_day(self) -> dict:
        with self.lock:
            self.awaiting_human = False
            _auto_actor_day(self.world, self.minds, self.possessed, self.rng)
            snap = self._snapshot_unlocked()
            self._broadcast("state", snap)
            return snap

    def end_turn(self) -> dict:
        with self.lock:
            self.awaiting_human = False
            _auto_actor_day(self.world, self.minds, self.possessed, self.rng)
            snap = self._snapshot_unlocked()
            self._broadcast("state", snap)
            return snap

    def set_config(self, *, pause_for_human: bool | None = None) -> dict:
        with self.lock:
            if pause_for_human is not None:
                self.pause_for_human = bool(pause_for_human)
            if not self.pause_for_human or not self._human_has_pending_turn():
                self.awaiting_human = False
            elif self.playing:
                self.awaiting_human = True
            snap = self._snapshot_unlocked()
            self._broadcast("state", snap)
            return {
                "pause_for_human": self.pause_for_human,
                "awaiting_human": self.awaiting_human,
                "playing": self.playing,
                "speed": self.speed,
            }

    def set_play(self, playing: bool, speed: float | None = None) -> dict:
        with self.lock:
            self.playing = bool(playing)
            if speed is not None:
                self.speed = max(0.25, min(20.0, float(speed)))
            if self.playing and self._human_has_pending_turn():
                self.awaiting_human = True
                snap = self._snapshot_unlocked()
                self._broadcast("state", snap)
            elif not self.playing and self.awaiting_human:
                self.awaiting_human = False
            return {
                "playing": self.playing,
                "speed": self.speed,
                "pause_for_human": self.pause_for_human,
                "awaiting_human": self.awaiting_human,
            }

    def possess(self, agent: str, enabled: bool) -> dict:
        with self.lock:
            if agent not in self.world.people:
                raise KeyError(f"Unknown agent {agent!r}")
            if enabled:
                self.possessed.add(agent)
            else:
                self.possessed.discard(agent)
            if not self._human_has_pending_turn():
                self.awaiting_human = False
            elif self.playing:
                self.awaiting_human = True
            view_text = self.world.view(agent) if not self.world.people[agent].gone else f"{agent} is gone."
            entry = {
                "day": self.world.day,
                "ts": time.strftime("%H:%M:%S"),
                "kind": "possess" if enabled else "release",
                "target": agent,
                "result": f"{'Human took control of' if enabled else 'Released'} {agent}",
            }
            self.interventions.append(entry)
            snap = self._snapshot_unlocked()
            self._broadcast("state", snap)
            return {"snapshot": snap, "view": view_text, "entry": entry}

    def agent_view(self, agent: str) -> dict:
        with self.lock:
            if agent not in self.world.people:
                raise KeyError(f"Unknown agent {agent!r}")
            p = self.world.people[agent]
            view_text = self.world.view(agent) if not p.gone else f"{agent} is gone."
            return {"agent": agent, "possessed": agent in self.possessed, "view": view_text}

    def intervene_act(self, agent: str, action: dict) -> dict:
        with self.lock:
            if agent not in self.world.people:
                raise KeyError(f"Unknown agent {agent!r}")
            p = self.world.people[agent]
            if p.gone:
                raise ValueError(f"{agent} is gone")
            # Respect real physics: do not grant extra works.
            res = self.world.act(agent, action)
            if self.awaiting_human and not self._human_has_pending_turn():
                self.awaiting_human = False
            entry = {
                "day": self.world.day,
                "ts": time.strftime("%H:%M:%S"),
                "kind": f"act:{action.get('do')}",
                "target": agent,
                "params": action,
                "result": res,
            }
            self.interventions.append(entry)
            snap = self._snapshot_unlocked()
            self._broadcast("state", snap)
            return {"result": res, "view": self.world.view(agent), "snapshot": snap, "entry": entry}

    def intervene_world(self, kind: str, params: dict) -> dict:
        with self.lock:
            w = self.world
            result = ""
            if kind == "set_by_hand":
                val = max(0.1, min(1.0, float(params["by_hand"])))
                w.by_hand = val
                result = f"Set by_hand cap to {val:.2f} (max {3.0 * val:.2f} E/work)"
            elif kind == "energy_grant":
                amt = float(params.get("amount", 5.0))
                target = str(params.get("target", "all"))
                hundredths = round(amt * 100)
                targets = w.living() if target == "all" else [w.people[target]]
                for p in targets:
                    if hundredths >= 0:
                        w.bring(p, E, hundredths)
                        if not p.awake and p.has[E] > 0:
                            p.awake, p.asleep = True, 0
                    else:
                        w.spend(p, min(p.has[E], -hundredths), "intervention")
                result = f"Adjusted energy by {amt:+.2f} for {len(targets)} being(s)"
            elif kind == "store_shock":
                idx = int(params.get("store_id", 0))
                pct = float(params.get("delta_pct", -25.0))
                st = w.stores[idx]
                delta = round(st["most"] * (pct / 100.0))
                st["left"] = max(0, min(st["most"], st["left"] + delta))
                result = f"Store #{idx} adjusted by {pct:+.0f}% → {st['left']/100:.0f}/{st['most']/100:.0f} E"
            elif kind == "world_post":
                text = str(params.get("text", "")).strip()
                if not text:
                    raise ValueError("world_post requires non-empty text")
                speaker = next((p.name for p in w.awake()), None)
                if not speaker:
                    raise ValueError("No awake being available to host world board")
                out = w.act(speaker, {"do": "write", "to": "new", "what": "", "units": 0, "text": f"[WORLD NOTICE] {text}"})
                result = f"Published world notice: {out}"
            else:
                raise ValueError(f"Unknown world intervention {kind!r}")

            entry = {
                "day": w.day,
                "ts": time.strftime("%H:%M:%S"),
                "kind": f"world:{kind}",
                "target": str(params.get("target", "world")),
                "params": params,
                "result": result,
            }
            self.interventions.append(entry)
            snap = self._snapshot_unlocked()
            self._broadcast("state", snap)
            return {"result": result, "snapshot": snap, "entry": entry}

    def live_scorecard(self, *, audit_limit: int = 30) -> dict:
        with self.lock:
            game = self._live_game_dict_unlocked()
        return institutions_v2.score(game, audit_limit=audit_limit)

    def archive(self, rec_id: str = "") -> console_archive.Archive:
        """All the words of a recorded world, of the run being followed (``tail``), or of the demo (no id)."""
        if not rec_id:
            with self.lock:
                return console_archive.Archive(self._live_game_dict_unlocked())
        with self.lock:
            tailed = self._tail_path
        if rec_id == "tail" and not tailed:
            raise KeyError("no run is being followed")
        path = Path(tailed) if rec_id == "tail" else next((Path(r["path"]) for r in list_recordings() if r["id"] == rec_id), None)
        if path is None:
            raise KeyError(f"no recorded world called {rec_id!r}")
        stamp = (str(path), path.stat().st_mtime)
        with self.lock:
            if self._archive is None or self._archive[0] != stamp:
                self._archive = (stamp, console_archive.Archive(json.loads(path.read_text())))
            return self._archive[1]

    def export_snapshot(self) -> dict:
        with self.lock:
            game = self._live_game_dict_unlocked()
            sc = institutions_v2.score(game, audit_limit=30)
            LIVE_EXPORT_DIR.mkdir(parents=True, exist_ok=True)
            out_path = LIVE_EXPORT_DIR / f"{game['name']}.json"
            out_path.write_text(json.dumps({"game": game, "scorecard": sc}, indent=2, ensure_ascii=False) + "\n")
            return {"path": str(out_path.relative_to(ROOT)), "scorecard": sc}

    def _resolve_tail_path(self, rec_id: str | None = None, path: str | None = None) -> Path:
        if path:
            rp = Path(path)
            if rp.is_dir():
                rp = rp / "game.json"
            if not rp.exists():
                raise ValueError(f"Game file not found: {rp}")
            return rp
        if rec_id:
            match = next((r for r in list_recordings() if r["id"] == rec_id), None)
            if match:
                return Path(match["path"])
            folder_name = rec_id.removeprefix("live:")
            cand = hr.OUT / folder_name / "game.json"
            if cand.exists():
                return cand
            raise KeyError(f"Unknown tail target {rec_id!r}")
        raise ValueError("start_tail requires 'id' or 'path'")

    def start_tail(
        self,
        *,
        rec_id: str | None = None,
        path: str | None = None,
        poll_interval: float = 2.0,
    ) -> dict:
        target = self._resolve_tail_path(rec_id=rec_id, path=path)
        self.stop_tail()
        tailer = console_events.LiveRunTailer(
            target,
            on_update=lambda payload: self._broadcast("tail", payload),
            poll_interval=poll_interval,
        )
        with self.lock:
            self._tailer = tailer
            self._tail_path = str(target)
        initial = tailer.poll_once()
        tailer.start()
        return {
            "tailing": True,
            "path": str(target),
            "day": initial["day"] if initial else 0,
            "frames_count": initial["frames_count"] if initial else 0,
            "cost_ledger": initial["cost_ledger"] if initial else None,
        }

    def stop_tail(self) -> dict:
        with self.lock:
            tailer = self._tailer
            prev_path = self._tail_path
            self._tailer = None
            self._tail_path = None
        if tailer is not None:
            tailer.stop()
        return {"tailing": False, "stopped_path": prev_path}

    def close(self) -> None:
        self._stop.set()
        self.stop_tail()

    def _loop(self) -> None:
        try:
            while not self._stop.is_set():
                with self.lock:
                    run = self.playing
                    spd = self.speed
                    if run and self._human_has_pending_turn():
                        was_awaiting = self.awaiting_human
                        self.awaiting_human = True
                        if not was_awaiting:
                            snap = self._snapshot_unlocked()
                            self._broadcast("state", snap)
                        run = False
                if run:
                    try:
                        self.step_day()
                    except (RuntimeError, ValueError, KeyError, AssertionError):
                        with self.lock:
                            self.playing = False
                    time.sleep(max(0.08, 1.2 / spd))
                else:
                    time.sleep(0.15)
        finally:
            self.stop_tail()


def list_recordings() -> list[dict]:
    items = []
    if WHOLE_DIR.exists():
        for p in sorted(WHOLE_DIR.glob("*.json"), reverse=True):
            items.append({
                "id": p.stem,
                "label": p.stem,
                "source": "committed",
                "path": str(p),
                "size_mb": round(p.stat().st_size / 1e6, 2),
            })
    if hr.OUT.exists():
        for folder in sorted(hr.OUT.glob("sandbox-*"), reverse=True):
            gp = folder / "game.json"
            if gp.exists():
                items.append({
                    "id": f"live:{folder.name}",
                    "label": f"{folder.name} (active run)",
                    "source": "active_run",
                    "path": str(gp),
                    "size_mb": round(gp.stat().st_size / 1e6, 2),
                })
    return items


def make_handler(engine: ConsoleEngine):
    rec_cache: dict[str, tuple[float, dict]] = {}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):  # quiet logs
            pass

        def _send_json(self, data: dict | list, status: int = HTTPStatus.OK) -> None:
            raw = json.dumps(data, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _read_json(self) -> dict:
            n = int(self.headers.get("Content-Length", "0"))
            if n <= 0:
                return {}
            return json.loads(self.rfile.read(n).decode())

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            p = parsed.path
            qs = parse_qs(parsed.query)

            if p in ("/", "/index.html", "/console.html"):
                html = DASHBOARD_HTML.read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(html)))
                self.end_headers()
                self.wfile.write(html)
                return

            if p == "/world_lab" or p.startswith("/world_lab/"):
                rel = unquote(p[len("/world_lab/"):]) if p.startswith("/world_lab/") else ""
                if not rel or rel.endswith("/"):
                    rel = f"{rel}index.html"
                if rel.startswith("/") or Path(rel).is_absolute():
                    self._send_json({"error": "Forbidden"}, HTTPStatus.FORBIDDEN)
                    return
                base = WORLD_LAB_DIR.resolve()
                target = (base / rel).resolve()
                if not target.is_relative_to(base):
                    self._send_json({"error": "Forbidden"}, HTTPStatus.FORBIDDEN)
                    return
                if not target.is_file():
                    self._send_json({"error": f"Not found: {p}"}, HTTPStatus.NOT_FOUND)
                    return
                raw = target.read_bytes()
                mime = STATIC_MIME_TYPES.get(target.suffix.lower(), "application/octet-stream")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", mime)
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return

            if p == "/api/health":
                self._send_json({"ok": True})
                return

            if p == "/api/recordings":
                self._send_json({"recordings": list_recordings()})
                return

            if p == "/api/recording":
                rec_id = (qs.get("id") or [""])[0]
                match = next((r for r in list_recordings() if r["id"] == rec_id), None)
                if not match:
                    self._send_json({"error": f"Unknown recording {rec_id!r}"}, HTTPStatus.NOT_FOUND)
                    return
                rp = Path(match["path"])
                mtime = rp.stat().st_mtime
                cached = rec_cache.get(rec_id)
                if cached and cached[0] == mtime:
                    self._send_json(cached[1])
                    return
                payload = build_recorded_payload(rp)
                rec_cache[rec_id] = (mtime, payload)
                self._send_json(payload)
                return

            if p.startswith("/api/archive/"):
                asked = {k: v[0] for k, v in qs.items()}
                try:
                    self._send_json(console_archive.answer(engine.archive(asked.get("id", "")), p.removeprefix("/api/archive/"), asked))
                except KeyError as e:
                    self._send_json({"error": str(e.args[0])}, HTTPStatus.NOT_FOUND)
                except ValueError as e:
                    self._send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
                return

            if p == "/api/live/state":
                self._send_json(engine.snapshot())
                return

            if p == "/api/live/scorecard":
                self._send_json(engine.live_scorecard())
                return

            if p == "/api/live/view":
                agent = (qs.get("agent") or [""])[0]
                try:
                    self._send_json(engine.agent_view(agent))
                except KeyError as e:
                    self._send_json({"error": str(e)}, HTTPStatus.NOT_FOUND)
                return

            if p == "/api/events":
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "keep-alive")
                self.end_headers()
                q = engine.subscribe()
                try:
                    init_msg = f"event: state\ndata: {json.dumps(engine.snapshot(), ensure_ascii=False)}\n\n"
                    self.wfile.write(init_msg.encode())
                    self.wfile.flush()
                    while True:
                        try:
                            msg = q.get(timeout=15.0)
                            self.wfile.write(msg.encode())
                            self.wfile.flush()
                        except queue.Empty:
                            self.wfile.write(b": keepalive\n\n")
                            self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass
                finally:
                    engine.unsubscribe(q)
                return

            self._send_json({"error": f"Not found: {p}"}, HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:
            p = urlparse(self.path).path
            try:
                body = self._read_json()
                if p == "/api/live/start":
                    raw_size = body.get("size", 200)
                    size_val = None if raw_size in (None, "", "auto") else int(raw_size)
                    snap = engine.start_live(
                        world_kind=body.get("world_kind", "bare_hands"),
                        seed=int(body.get("seed", 1701)),
                        people=int(body.get("people", 50)),
                        size=size_val,
                    )
                    self._send_json(snap)
                elif p == "/api/live/step":
                    self._send_json(engine.step_day())
                elif p == "/api/live/play":
                    self._send_json(engine.set_play(True, body.get("speed")))
                elif p == "/api/live/pause":
                    self._send_json(engine.set_play(False))
                elif p == "/api/live/config":
                    self._send_json(engine.set_config(pause_for_human=body.get("pause_for_human")))
                elif p == "/api/live/end-turn":
                    self._send_json(engine.end_turn())
                elif p == "/api/tail/start":
                    self._send_json(engine.start_tail(rec_id=body.get("id"), path=body.get("path")))
                elif p == "/api/tail/stop":
                    self._send_json(engine.stop_tail())
                elif p == "/api/intervene/possess":
                    self._send_json(engine.possess(str(body["agent"]), bool(body.get("enabled", True))))
                elif p == "/api/intervene/act":
                    self._send_json(engine.intervene_act(str(body["agent"]), dict(body["action"])))
                elif p == "/api/intervene/world":
                    self._send_json(engine.intervene_world(str(body["kind"]), dict(body.get("params") or {})))
                elif p == "/api/intervene/export":
                    self._send_json(engine.export_snapshot())
                else:
                    self._send_json({"error": f"Not found: {p}"}, HTTPStatus.NOT_FOUND)
            except (KeyError, ValueError, TypeError) as e:
                self._send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8777)
    parser.add_argument("--no-browser", action="store_true")
    a = parser.parse_args()

    engine = ConsoleEngine()
    srv = ThreadingHTTPServer((a.host, a.port), make_handler(engine))
    url = f"http://{a.host}:{a.port}/"
    print(f"WORLD LAB · Geoscape Tactical Console → {url}  (Ctrl-C to stop)", flush=True)
    if not a.no_browser:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        engine.close()
        srv.server_close()


if __name__ == "__main__":
    main()
