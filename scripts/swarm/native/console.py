"""The server of WORLD LAB, a viewer for worlds of beings, in the manner of Alpha Centauri.

It serves ``dashboard/console.html`` and ``dashboard/world_lab/`` and gives them three kinds of worlds:

1. **Recorded worlds**: the histories under ``outputs/native/whole/*.json``, which models played, and the runs kept on this computer
   under ``.agentworld/runs/native/sandbox-*/``. The page opens on the newest of them.
2. **A running world**: the ``game.json`` of a run is watched, and each new day is passed on as it is written.
3. **A demo**: a ``BareHands``, ``FreeWords``, ``Shared`` or ``Crews`` world in memory whose beings are moved by a script and not by models. It costs
   nothing, it says everywhere that it is a demo, and it begins only when somebody asks for it. In it one can play a being.

What is sent, and what it means, is written down in ``dashboard/world_lab/README.md``.

    .venv/bin/python -m scripts.swarm.native.console --port 8777
"""

from __future__ import annotations

import argparse
import gzip
import json
import math
import queue
import random
import re
import subprocess
import threading
import time
import traceback
import webbrowser
from collections import Counter, OrderedDict, defaultdict
from collections.abc import Callable
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from itertools import pairwise
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from scripts.swarm.native import console_archive, console_events, handover, institutions_v2
from scripts.swarm.native import hive_run as hr
from scripts.swarm.native.anything import FIRST, RATED
from scripts.swarm.native.bare_hands import BareHands
from scripts.swarm.native.console_archive import (
    FELL,
    carried,
    design,
    machine,
    room,
    shares_of,
    shorten,
)
from scripts.swarm.native.crews import JOBS, Crews
from scripts.swarm.native.crews_check import Player
from scripts.swarm.native.free_words import FreeWords
from scripts.swarm.native.industry import FROM
from scripts.swarm.native.institutions_v2 import Followers
from scripts.swarm.native.open_world import OpenWorld
from scripts.swarm.native.relays import Relays
from scripts.swarm.native.sandbox import BODY, E, dist
from scripts.swarm.native.shared import Shared

ROOT = Path(__file__).resolve().parents[3]
DASHBOARD_HTML = ROOT / "dashboard" / "console.html"
WORLD_LAB_DIR = ROOT / "dashboard" / "world_lab"
WHOLE_DIR = ROOT / "outputs" / "native" / "whole"
LIVE_EXPORT_DIR = ROOT / "outputs" / "native" / "console_exports"

SCRIPT = "script"  # what stands where the name of a model would, for beings that no model plays
DEMO_SEED = 9001  # no world that models played or are to play begins with it
DEMO_LABEL = "Demo: moved by a script, not by models"
GROUND = "the ground"  # to whom one gives what one puts down
RUNNING = 20 * 60  # seconds since the last change within which a run counts as going on
DAY_WORDS, ALL_WORDS = 60_000, 6_000_000  # characters of text in a day's frame, and in all frames of a world together
ABOUT_MACHINES = 40_000  # characters in a frame for what all machines are, for their orders, and for what each could not do; of each of the three
PAGES, LINES, LINE = 20, 8, 240  # of the shared pages a frame carries: how many, the last lines of each, and characters of a line
SCORED_AT_ONCE = 60_000  # events; the scorecard of a longer history comes by itself, for it takes seconds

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
    "crews": Crews,
    "relays": Relays,
    "open_world": OpenWorld,
}
CREWS = "Crews: machines walk and take orders"
RELAYS = "Relays: crews by the hour, nightly energy leak, and four demand relays"
OPEN_WORLD = "Open World v3: six biomes, opaque anomalies, open synthesis, local voice & physical charters"
WORLD_LABELS = {  # the same in words, for whoever starts a demo
    "bare_hands": "Bare hands: words reach everywhere, and hands get less energy out of the ground",
    "free_words": "Free words: words cost nothing and reach everywhere",
    "shared": "Shared stores: all places of a region draw on one store of energy",
    "crews": CREWS,
    "relays": RELAYS,
    "open_world": OPEN_WORLD,
}

FIRST_ABOUTS = {row[1] for row in FIRST}
FIRST_BODIES = {about: ({job: RATED[job]}, sum(body.values())) for job, about, body, _ in FIRST}  # what the first machines do, and how much matter is in them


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


def _offline_engineer_of_crews(text: str, shares: dict) -> tuple[dict[str, float], str]:
    """The same for worlds in which machines walk: it goes by the names of the jobs, and by words for going."""
    words = set(re.findall(r"[a-z]+", (text or "").lower()))
    does = {k: 0.6 for k in JOBS if k in words} or _offline_engineer(text, shares)[0]
    if words & {"walks", "walking", "walker", "wheels", "legs", "cart", "wagon", "carrier", "porter"}:
        does = {**does, "go": 0.6}
    return does, "what its words say (offline engineer)"


def _gini(values: list[float]) -> float:
    vals = sorted(max(0.0, float(v)) for v in values)
    total = sum(vals)
    if not vals or total <= 0:
        return 0.0
    n = len(vals)
    return round(sum((2 * i - n + 1) * x for i, x in enumerate(vals)) / (n * total), 3)


def _terrain_from_world(w) -> dict:
    """The ground of a world: its places, its stores, and where its regions lie."""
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
    out = {"known": True, "size": w.size, "sites": sites, "stores": stores, "matter": list(w.matter)}
    if getattr(w, "biomes", None) is not None:
        out["biomes"] = w.biomes.grid(step=max(2, w.size // 32))
    regions = []
    for what, at in getattr(w, "centres", {}).items():
        far = [dist(a, at) for a, s in w.sites.items() if s["what"] == what and (what != E or s.get("deep"))]
        near = [d for d in far if d <= w.size / 6]  # a place that its region has drawn to itself lies within this of the centre
        regions.append({"x": at[0], "y": at[1], "what": what, "r": max(near, default=0), "places": len(near), "of": len(far), **({"deep": True} if what == E else {})})
    return {**out, "regions": regions} if regions else out


def _recorded_terrain(game: dict) -> dict:
    """The ground of a recorded world as it was on the first morning, or ``known: False`` if it cannot be made again."""
    w = console_archive.rebuild(game)
    if w is not None:
        out = _terrain_from_world(w)
        if game.get("biomes") and "biomes" not in out:
            out["biomes"] = game["biomes"]
        return out
    seen = [v for e in game.get("log") or [] if e["kind"] == "day" for row in (*e["people"].values(), *e["programs"].values()) for v in row[0]]
    size = int(game["size"]) if game.get("size") else max(seen, default=27) + 1
    sites = []
    if isinstance(game.get("sites"), dict):
        for k, s in game["sites"].items():
            try:
                sx, sy = (int(v) for v in str(k).split(","))
            except ValueError:
                continue
            sites.append({"x": sx, "y": sy, "what": s.get("what", ""), "left": round(float(s.get("rich", 1.0)) * 30.0, 2), "most": 60.0, "deep": round(float(s.get("deep", 0)) / 100.0, 1)})
    out = {"known": bool(sites), "size": size, "sites": sites, "stores": [], "matter": []}
    if game.get("biomes"):
        out["biomes"] = game["biomes"]
    return out


def _stores(terrain: dict, e: dict | None) -> list[dict] | None:
    """The stores of a world with what a ``stores`` event says was left in them."""
    if e is None or not terrain["stores"]:
        return None
    return [{**s, "left": round(a / 100.0, 1), "most": round(b / 100.0, 1), "pct": round(100.0 * a / max(1, b), 1)} for s, a, b in zip(terrain["stores"], e["left"], e["most"], strict=True)]


def _machines(names: list[str]) -> str:
    """ "machine 3", "machines 3 to 9 and 12", or "their own body" """
    numbers = sorted(n for n in map(machine, names) if n is not None)
    runs: list[list[int]] = []
    for n in numbers:
        if runs and runs[-1][-1] == n - 1:
            runs[-1].append(n)
        else:
            runs.append([n])
    said = [part for run in runs for part in ([f"{run[0]} to {run[-1]}"] if len(run) > 2 else map(str, run))]
    if not said:
        return "their own body"
    return f"machine{'s' * (len(numbers) > 1)} {', '.join(said[:-1])}{' and ' * (len(said) > 1)}{said[-1]}"


def _did(rows: list[tuple[int, dict]]) -> dict[str, dict]:
    """What every body did on a day by the hour, in numbers: {"program 3": {"got": {"copper": 4.2}, "gave": {"copper": 4}, "tiles": 12}}."""
    did: dict[str, dict] = defaultdict(lambda: defaultdict(Counter))
    for _, e in rows:
        k, by = e["kind"], e.get("by")
        if k in ("gather", "burn", "smelt"):
            did[by]["got"][E if k == "burn" else FROM.get(e["what"], e["what"]) if k == "smelt" else e["what"]] += e.get("got", 0)
        elif k in ("give", "take"):
            did[by]["gave" if k == "give" else "took"][e["what"]] += e.get("units", 0)
        elif k == "build":
            did[by]["built"][""] += e.get("units", 0)
        elif k == "move" and "from" in e:
            did[by]["tiles"][""] += dist(e["from"], e["to"])
        elif k == "ways":
            for who, way in e["ways"].items():
                did[who]["tiles"][""] += sum(dist(a[1:], b[1:]) for a, b in pairwise(way))
    out = {}
    for who, kinds in did.items():
        row = {k: round(n[""] / 100, 2) if k == "built" else n[""] if k == "tiles" else {t: round(v / 100, 2) for t, v in n.items() if v} for k, n in kinds.items()}
        out[who] = {k: v for k, v in row.items() if v}
    return out


def _under_orders(rows: list[tuple[int, dict]], people: list[dict], machines: list[dict], follow: Followers) -> dict:
    """Adds to everybody and to each machine whose orders it follows, what they are, what it could not do, and what it did that day.

    Only for worlds in which bodies work by the hour. With hundreds of machines the texts are shortened; ``/api/archive/machine`` has them whole.
    Returns what the frame counts of it.
    """
    did, trouble = _did(rows), {f"program {n}": said for _, e in rows if e["kind"] == "ways" for n, said in e["stuck"]}
    steps = {m["name"]: text for m in (*people, *machines) if (text := follow.orders.get(m["name"], (0, ""))[1])}
    for m in machines:
        m |= {"boss": follow.boss.get(m["name"]), "trouble": trouble.get(m["name"], ""), "orders": steps.get(m["name"], "")}
    for p in people:
        p["orders"] = steps.get(p["name"], "")
    for key in ("about", "orders", "trouble"):
        bodies = [m for m in (*machines, *(people if key == "orders" else ())) if m[key]]
        most = room([len(m[key]) for m in bodies], ABOUT_MACHINES)
        for m in bodies:
            m[key], cut = shorten(m[key], most)
            if cut:
                m["cut"] = True
                if key == "orders" and ";" in m[key]:  # whole steps only
                    m[key] = m[key].rpartition(";")[0]
    for m in (*people, *machines):
        m["did"] = did.get(m["name"], {})
        for key in ("boss", "orders", "trouble", "did"):
            if key in m and not m[key]:
                del m[key]
    return {
        "machines_with_orders": sum("orders" in m for m in machines),
        "machines_in_trouble": sum("trouble" in m for m in machines),
        "machine_tiles": sum(row.get("tiles", 0) for who, row in did.items() if machine(who) is not None),
        "deliveries": sum(e.get("times", 1) for _, e in rows if e["kind"] == "give" and carried(e)),
    }


def _pieces(day: int, rows: list[tuple[int, dict]], where: dict, minds: dict[str, str], most: int) -> dict:
    """All that was said, written and given on a day and what became of whom, in order, and nothing left out.

    What machines hand over, put down and build by order is not among it. It stands with each machine, under ``did``.

    ``where``: where every being and machine is drawn. ``most``: characters of a text; a longer one is shortened and carries ``cut``.
    """
    comms, arcs, books = [], [], defaultdict(lambda: {"public": 0, "private": 0})
    gifts = lines = 0  # between two beings; and how many arcs there are to draw

    def words(e: dict) -> dict:
        text, cut = shorten(str(e.get("text") or ""), most)
        return {"text": text, "cut": True} if cut else {"text": text}

    def arc(i: int, kind: str, a: str, z: str, **more) -> None:
        nonlocal lines
        lines += 1
        if a in where and z in where:
            (x1, y1), (x2, y2) = where[a], where[z]
            arcs.append({"i": i, "kind": kind, "day": day, "from": a, "to": z, "x1": x1, "y1": y1, "x2": x2, "y2": y2, **more})

    came = console_archive.came_of_force(rows)
    for i, e in rows:
        k, by = e["kind"], e.get("by") or e.get("name") or ""
        if k in FELL:
            k, by = "broken", f"program {e['number']}"
        if carried(e):
            continue
        piece = {"i": i, "day": day, "kind": k, "by": by, "model": minds.get(by, "machine" if machine(by) else SCRIPT)}
        if "hour" in e:
            piece["hour"] = e["hour"]
        if e.get("by_orders"):
            piece |= {"by_orders": True, "times": e.get("times", 1)}
        if k == "give" and e["to"] == GROUND:
            units, said = round(float(e.get("units", 0)) / 100.0, 2), words(e)
            comms.append({**piece, "kind": "put down", "to": GROUND, "what": e["what"], "units": units, **said, "text": f"put {units:g} {e['what']} on the ground{': ' if said['text'] else ''}{said['text']}"})
        elif k == "give" and str(e["to"]).startswith("anomaly"):  # a landmark has no place among the people and the machines to draw a line to
            units, said = round(float(e.get("units", 0)) / 100.0, 2), words(e)
            comms.append({**piece, "to": e["to"], "what": e["what"], "units": units, **said, "text": f"put {units:g} {e['what']} into {e['to']}{': ' if said['text'] else ''}{said['text']}"})
        elif k == "give":
            arc(i, "give", by, e["to"], what=e["what"], units=round(float(e.get("units", 0)) / 100.0, 2), **words(e), **{k: e[k] for k in ("by_orders", "times") if k in e})
            gifts += by in minds and e["to"] in minds
        elif k == "say":
            to = e.get("to")
            comms.append({**piece, "to": ", ".join(to) if isinstance(to, list) else str(to or ""), **words(e)})
            if isinstance(to, list) and len(to) == 1:
                arc(i, "say", by, to[0])
        elif k == "wrote":
            comms.append({**piece, "to": f"page {e['number']}", "number": e["number"], **words(e)})
        elif k == "build":
            comms.append({**piece, "to": f"machine {e['number']}", "number": e["number"], "text": f"put {float(e.get('units', 0)) / 100:.1f} {e.get('what')} into machine {e['number']}"})
        elif k == "born":
            comms.append({**piece, "to": e["name"], "text": f"{e['name']} came into the world from {by}"})
        elif k == "orders":
            said = words(e)
            comms.append({**piece, "to": _machines(e["to"]), **said, "text": said["text"] or "no orders any more"})
        elif k == "force":
            whom = f"machine {machine(e['on'])}" if machine(e["on"]) is not None else e["on"]
            comms.append({**piece, "to": whom, "text": f"used force against {whom}" + (f": {came[i]['did']}" if i in came else "")})
        elif k == "broken":
            comms.append({**piece, "to": "", "night": True, "number": e["number"], "text": f"machine {e['number']} fell to pieces"})
        elif k == "relay":
            rid = e.get("id")
            reward = round(float(e.get("reward") or 0) / 100.0, 2)
            extra = {"at": list(e["at"])} if isinstance(e.get("at"), list) else {}
            comms.append({**piece, **extra, "to": f"relay {rid}" if rid is not None else "relay", "id": rid, "reward": reward, "text": f"completed relay #{rid} for {reward:.1f} energy" if rid is not None else f"completed a relay for {reward:.1f} energy"})
        elif k == "signal":
            to = e.get("to")
            comms.append({**piece, "to": ", ".join(to) if isinstance(to, list) else str(to or ""), "via": list(e.get("via") or ()), **words(e)})
            if isinstance(to, list) and len(to) == 1:
                arc(i, "say", by, to[0])
        elif k == "anomaly":
            comms.append({**piece, "to": f"anomaly {e.get('id')}", "id": e.get("id"), "archetype": e.get("archetype"), "text": f"activated anomaly #{e.get('id')} ({e.get('archetype', 'landmark')})"})
        elif k == "combine" and e.get("outcome") and e.get("outcome") != "nothing":
            got_u = round(float(e.get("got") or 0) / 100.0, 2)
            comms.append({**piece, "to": "", "outcome": e["outcome"], "got": got_u, "text": f"synthesized {got_u:g} {e['outcome']}"})
        elif k == "sign":
            comms.append({**piece, "to": f"writing {e.get('number')}", "number": e.get("number"), "signers": list(e.get("signers") or ()), "text": f"signed writing {e.get('number')} ({len(e.get('signers') or ())} hands)"})
        elif k == "post":
            comms.append({**piece, "to": f"writing {e.get('number')}", "number": e.get("number"), "text": f"posted stele #{e.get('number')}"})
        elif k == "world_event":
            comms.append({**piece, "by": "The land", "model": SCRIPT, "to": "", "event": e.get("event"), "text": str(e.get("text") or e.get("event") or "world event")})
        elif k in ("died", "asleep", "woke"):  # that turns out in the night after the day
            comms.append({**piece, "to": "", "night": True, "text": {"died": f"{by} is gone for good", "asleep": f"{by} did not wake for want of energy", "woke": f"{by} woke up again"}[k]})
        elif k in console_archive.BOOK:
            for book in ("public", "private"):
                if e.get(book):
                    books[by][book] += 1
    return {"comms": comms, "arcs": arcs, "arcs_total": lines, "books": dict(books), "gifts": gifts}


def _texts(rows: list[tuple[int, dict]]) -> list[int]:
    return [len(str(e.get("text") or "")) for _, e in rows if e["kind"] in (*console_archive.TALK, "orders")]


def _measures(people: list[dict], start: int) -> dict:
    """What is counted of the beings at one moment."""
    energies = [p["energy"] for p in people if p["alive"]]
    top = sorted(energies, reverse=True)[:10]
    by_model = {}
    for m in sorted({p["model"] for p in people}):
        ms = [p for p in people if p["model"] == m]
        by_model[m] = {
            "seats": len(ms),
            "alive": sum(p["alive"] for p in ms),
            "awake": sum(p["awake"] for p in ms),
            "mean_energy": round(sum(p["energy"] for p in ms if p["alive"]) / max(1, len(ms)), 2),
        }
    return {
        "awake": sum(p["awake"] for p in people),
        "living": sum(p["alive"] for p in people),
        "start": start,
        "gini": _gini(energies),
        "top10_share": round(100.0 * sum(top) / sum(energies), 1) if sum(energies) > 0 else 0.0,
        "by_model": by_model,
    }


def _alerts(found: list[dict]) -> dict:
    return {"incidents": found[: console_events.MOST_ALERTS], "incidents_total": len(found)}


def demo_label(people: int, size: int) -> str:
    """What the page has to say of a demo, and that its map is not the one a world of so many beings has."""
    natural = max(12, round(math.sqrt(people * 16)))  # as in regions.py
    return DEMO_LABEL if size == natural else f"{DEMO_LABEL} (map {size}x{size} instead of {natural}x{natural})"


def _live_world_snapshot(
    w,
    possessed: set[str],
    interventions: list[dict],
    *,
    pause_for_human: bool = False,
    awaiting_human: bool = False,
) -> dict:
    """The demo as it stands now: the day that is being played, and the words and gifts of it and of the day before."""
    people = [{
        "name": p.name,
        "model": SCRIPT,
        "x": p.at[0],
        "y": p.at[1],
        "awake": bool(p.awake) and not p.gone,
        "alive": not p.gone,
        "energy": round(p.has[E] / 100.0, 2),
        "works": int(p.works),
        "inv": {k: round(v / 100.0, 2) for k, v in p.has.items() if v > 0 and k != E},
        "possessed": p.name in possessed,
        "asleep_days": int(p.asleep),
    } for p in w.people.values()]

    builders: dict[int, set[str]] = defaultdict(set)
    deep: Counter[int] = Counter()
    hand_e = 0.0
    follow = Followers()
    maker = {z.n: z.by for z in w.programs.values()}
    for i, e in enumerate(w.log):
        follow.read(i, e)
        if e["kind"] == "program":
            maker[e["number"]] = follow.owner(e["by"]) or e["by"]
        elif e["kind"] == "build":
            builders[e["number"]].add(follow.owner(e["by"]) or e["by"])
        elif e["kind"] == "gather" and e["what"] == E:
            n = machine(e["by"])
            if n is None:
                hand_e += e["got"] / 100.0
            elif e.get("deep"):
                deep[n] += e["got"] / 100.0

    machines = [{
        "id": z.n,
        "name": z.name,
        "maker": maker[z.n],
        **({"made_by": z.by} if maker[z.n] != z.by else {}),
        "x": z.at[0],
        "y": z.at[1],
        "about": z.about,
        "does": {k: round(float(v), 2) for k, v in z.does.items() if v},
        "kind": _machine_kind(z.about, z.does, deep[z.n]),
        "strength": round(float(z.strength()), 2),
        "matter_total": round(sum(z.body.values()) / 100.0, 1),
        "energy": round(z.has[E] / 100.0, 2),
        "locked": bool(z.lock),
        "builders": sorted(builders[z.n]),
        "deep_energy": round(deep[z.n], 2),
        "initial": z.about in FIRST_ABOUTS,
    } for z in w.programs.values() if not z.gone]

    archive = console_archive.Archive({"minds": {n: SCRIPT for n in w.people}, "log": w.log, "demo": True})
    written: dict[int, list[dict]] = defaultdict(list)
    radar, found = console_events.Radar(w.people), []
    terrain = _terrain_from_world(w)
    for day in range(1, w.day + 1):
        rows = archive.rows(day)
        _write_down(written, day, rows)
        now = day == max(1, w.day - 1)
        alerts = radar.day(day, rows, {p.name: p.asleep for p in w.living() if p.asleep} if now else None, terrain["stores"] if now else _stores(terrain, archive.stores(day)))
        found = alerts + found if day >= w.day - 1 else []
    recent = {day: archive.rows(day) for day in (w.day - 1, w.day) if day >= 1}
    where = {**{p["name"]: (p["x"], p["y"]) for p in people}, **{z.name: z.at for z in w.programs.values()}, **{r.name: r.at for r in getattr(w, "relays", {}).values()}}
    counted = _under_orders(archive.rows(max(1, w.day - 1)), people, machines, follow) if isinstance(w, Crews) else {}
    most = room([n for rows in recent.values() for n in _texts(rows)], DAY_WORDS)
    got = [_pieces(day, rows, where, archive.minds, most) for day, rows in recent.items()]
    comms, arcs = [c for g in got for c in g["comms"]], [a for g in got for a in g["arcs"]]
    found.sort(key=lambda a: console_events.SEVERITY_ORDER[a["severity"]])
    return {
        "mode": "live",
        "demo": True,
        "label": demo_label(len(people), w.size),
        "seed": w.seed,
        "day": w.day,
        "by_hand": round(float(getattr(w, "by_hand", 1.0)), 2),
        "pause_for_human": bool(pause_for_human),
        "awaiting_human": bool(awaiting_human),
        "terrain": terrain,
        "people": people,
        "machines": machines,
        **_shown_pages(written),
        "arcs": arcs,
        "arcs_total": sum(g["arcs_total"] for g in got),
        "comms": comms[::-1],
        "comms_total": len(comms),
        "books": {who: {b: sum(g["books"].get(who, {}).get(b, 0) for g in got) for b in ("public", "private")} for who in sorted({who for g in got for who in g["books"]})},
        "interventions": interventions[-30:][::-1],
        "metrics": {
            **_measures(people, len(people)),
            "hand_energy": round(hand_e, 1),
            "deep_energy": round(sum(deep.values()), 1),
            "machines_count": len(machines),
            "writings_lines": sum(len(ls) for ls in written.values()),
            "recent_transfers": sum(g["gifts"] for g in got),
            **counted,
        },
        **_alerts(found),
    }


def _write_down(written: dict[int, list[dict]], day: int, rows: list[tuple[int, dict]]) -> None:
    """Add the lines of a day to the shared pages."""
    for i, e in rows:
        if e["kind"] == "wrote":
            text, cut = shorten(str(e.get("text") or ""), LINE)
            written[e["number"]].append({"i": i, "day": day, "by": e["by"], "text": text, **({"cut": True} if cut else {})})


def _shown_pages(written: dict[int, list[dict]]) -> dict:
    """The pages last written on, newest first, with their last lines. The archive has them all and whole."""
    last = sorted(written.items(), key=lambda kv: -kv[1][-1]["i"])[:PAGES]
    return {"writings": [{"id": n, "by": ls[0]["by"], "total_lines": len(ls), "lines": ls[-LINES:]} for n, ls in last], "writings_total": len(written)}


def _auto_actor_day(w, tiers: dict[str, str], possessed: set[str], rng: random.Random) -> None:
    """One day of the demo: a script moves everybody, at no cost. ``tiers``: some of the figures plan more than others, in the mix in which models have seats."""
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
        model = tiers.get(p.name, "qwen4")
        # A third of the figures neither plan nor write; who does is dealt out with the seats
        can_coordinate = model in ("deepseek41", "qwen4", "kimi31pro", "inkling2mini")

        # 1. Rescue a nearby sleeping neighbor if wealthy
        if p.has[E] > 1800:
            sleepers = [
                q for q in w.people.values()
                if not q.gone and not q.awake and q is not p and dist(p.at, q.at) <= 2
            ]
            if sleepers and rng.random() < 0.35:
                target = sleepers[0]
                w.act(p.name, {"do": "give", "to": target.name, "what": E, "units": 2.0, "text": "wake up, and repay when able"})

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
                            w.act(p.name, {"do": "write", "to": "new" if not w.writings else f"writing {min(w.writings)}", "what": "", "units": 0, "text": f"Added {parts} to {z.name} at {z.at[0]},{z.at[1]}, seeking salt & ore suppliers."})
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
            w.act(p.name, {"do": "say", "to": "all", "what": "", "units": 0, "text": f"At {p.at[0]},{p.at[1]} with {p.has[E]/100:.1f}E, open to ore/salt trades or shared well terms."})

    w.end_day()


def _crews_day(w, players: dict[str, Player], possessed: set[str], rng: random.Random) -> None:
    """One day of the demo of a world in which bodies work by the hour. ``crews_check.Player`` moves everybody, each at an hour of the morning."""
    told = len(w.log)
    for hour, name in sorted((round(rng.uniform(0, 6), 2), p.name) for p in w.awake() if p.name not in possessed):
        w.pass_time(hour)
        w.hour = hour
        p = w.people[name]
        if p.gone or not p.awake:
            continue
        players.setdefault(name, Player(w, name, "hand")).day()  # one who came into the world since works by hand
        mine = [e for e in w.log[told:] if e["kind"] == "orders" and e["by"] == name and e["to"] != ["self"]]
        if mine and rng.random() < 0.3:
            w.act(name, {"do": "say", "to": "all", "what": "", "units": 0, "text": f"{mine[-1]['to'][0].capitalize()} now has these orders: {mine[-1]['text']}."})
        told = len(w.log)
    w.end_day()


def _crews_players(w) -> dict[str, Player]:
    """Those who can reach matter and energy have machines that walk, and the others work by hand."""
    out = {}
    for name in w.people:
        p = Player(w, name, "crew")
        able = p.best(E) and any(w.sites[a]["what"] not in (E, "salt") for a in p.knows)
        out[name] = p if able else Player(w, name, "hand")
    return out


def _normalize_relays(raw: list[dict] | None) -> list[dict]:
    """Convert raw hundredths-scaled relay snapshots into display float units."""
    if not raw:
        return []
    out = []
    for r in raw:
        if not isinstance(r, dict) or "x" not in r or "y" not in r:
            continue
        item = {
            "id": r.get("id"),
            "x": int(r["x"]),
            "y": int(r["y"]),
            "need": {str(k): round(float(v) / 100.0, 2) for k, v in (r.get("need") or {}).items()},
            "store": {str(k): round(float(v) / 100.0, 2) for k, v in (r.get("store") or {}).items() if float(v) > 0},
            "reward": round(float(r.get("reward") or 0) / 100.0, 2),
        }
        if r.get("rotates_day") is not None:
            item["rotates_day"] = int(r["rotates_day"])
        out.append(item)
    return out


def _normalize_anomalies(raw: list[dict] | None) -> list[dict]:
    if not raw:
        return []
    out = []
    for a in raw:
        if not isinstance(a, dict) or "x" not in a or "y" not in a:
            continue
        out.append({
            "id": a.get("id"),
            "x": int(a["x"]),
            "y": int(a["y"]),
            "archetype": a.get("archetype", ""),
            "title": a.get("title", f"Anomaly #{a.get('id')}"),
            "clue": a.get("clue", ""),
            "discovered": bool(a.get("discovered")),
            "active": bool(a.get("active")),
            "active_until": int(a.get("active_until") or 0),
            "activations": int(a.get("activations") or 0),
            "store": {str(k): round(float(v) / 100.0, 2) for k, v in (a.get("store") or {}).items() if float(v) > 0},
        })
    return out


def build_recorded_payload(path: Path) -> dict:
    """A history as one frame for each day: what happened on it, and how everything stood when it was over.

    The log writes down how things stand in the morning. The state at the end of day D is therefore what the log says of the morning of day D + 1,
    and a world of 30 days has the frames 1 to 30.
    """
    game = json.loads(path.read_text())
    archive = console_archive.Archive(game)
    log, minds = archive.log, archive.minds
    terrain = _recorded_terrain(game)
    first, last = archive.days if archive.mornings else (1, 0)
    start = len(minds) - sum(e["kind"] == "born" for e in log)

    about: dict[int, str] = {}
    maker: dict[int, str] = {}
    made_by: dict[int, str] = {}  # the machine that built a machine, where it is known whose orders that one followed
    follow = Followers()
    does: dict[int, dict] = {}
    put: dict[int, Counter[str]] = defaultdict(Counter)  # what matter was put into each machine
    judged: dict[tuple, dict] = {}  # the engineer judges each design once, and only then is it written down what it does
    body: Counter[int] = Counter()
    weighed: dict[int, int] = {}  # a world by the hour writes down each night how much matter each machine still has
    builders: dict[int, set[str]] = defaultdict(set)
    deep: Counter[int] = Counter()
    written: dict[int, list[dict]] = defaultdict(list)
    since: dict[str, int] = {}  # the first morning on which one did not wake
    lines = 0
    hand = 0.0
    leaked = 0.0
    relays_done = 0
    compounds_made = 0
    anomalies_act = 0
    charters_signed = 0
    sealed_count = 0
    custodians: dict[int, list[str]] = {}
    held_writings: dict[int, set[int]] = defaultdict(set)
    radar, seen = console_events.Radar(minds), set()
    # Nothing in a history says how much of a machine rust and work have eaten. Since the written worlds its strength is its matter in pieces of
    # BODY, rounded up, and so sets an upper limit; before that, what was put in is all one knows.
    tells = any(e["kind"] in ("wrote", "stores") for e in log)
    each = max(DAY_WORDS // 3, min(DAY_WORDS, ALL_WORDS // max(1, last)))

    frames = []
    state: dict = {}
    for day in range(first, last + 1):
        rows = archive.rows(day)
        morning, closed = state, day + 1 in archive.mornings
        if closed:
            state = log[archive.mornings[day + 1]]
        placed: dict[str, list[int]] = {}
        for i, e in rows:
            k = e["kind"]
            follow.read(i, e)
            if k == "program":
                n, by = int(e["number"]), e.get("by", "")
                about[n], maker[n], placed[f"program {n}"] = e.get("about", ""), follow.owner(by) or by, e["at"]
                if maker[n] != by:
                    made_by[n] = by
                if day == 1 and about[n] in FIRST_BODIES:
                    does[n], body[n] = FIRST_BODIES[about[n]]
            elif k == "rated":  # what the engineer said of it, and the words it goes by now
                does[int(e["number"])], about[int(e["number"])] = e["does"], e["text"]
                judged[design(e["text"], e["shares"])] = e["does"]
            elif k == "ways":
                weighed.update({int(n): int(m) for n, m in e.get("mass", [])})
            elif k == "build":
                n = int(e["number"])
                builders[n].add(follow.owner(e["by"]) or e["by"])
                body[n] += e.get("units", 0)
                put[n][e.get("what")] += e.get("units", 0)
                does[n] = judged.get(design(about.get(n, ""), shares_of(put[n])), does.get(n, {}))
            elif k == "gather" and e.get("what") == E:
                n = machine(str(e["by"]))
                if n is None:
                    hand += e.get("got", 0) / 100.0
                elif e.get("source") == "deep" or e.get("deep"):
                    deep[n] += e.get("got", 0) / 100.0
            elif k == "wrote":
                lines += 1
            elif k == "leak":
                leaked += (float(e.get("beings", 0)) + float(e.get("machines", 0)) + float(e.get("ground", 0))) / 100.0
            elif k == "relay":
                relays_done += 1
            elif k == "combine" and e.get("outcome") and e.get("outcome") != "nothing":
                compounds_made += 1
            elif k == "anomaly":
                anomalies_act += 1
            elif k == "sign":
                charters_signed += 1
            elif k in ("co_lock", "co_lock_transfer", "co_lock_drop", "co_lock_pruned"):
                custodians[int(e["number"])] = list(e.get("custodians") or ())
            elif k == "lock" and not e.get("on"):
                custodians.pop(int(e["number"]), None)
            elif k == "sealed_design":
                sealed_count += 1
            elif k == "writing handed":
                wid = int(e["number"])
                for s in held_writings.values():
                    s.discard(wid)
                to_name = str(e.get("to") or "")
                if to_name.startswith("program ") and to_name.split()[-1].isdigit():
                    held_writings[int(to_name.split()[-1])].add(wid)
            elif k in ("writing taken", "writing destroyed"):
                wid = int(e["number"])
                for s in held_writings.values():
                    s.discard(wid)
            elif k in ("removed", "broken", "fell apart") and "number" in e:
                held_writings.pop(int(e["number"]), None)
            elif k == "asleep":
                since[e["name"]] = e["day"]
            elif k in ("woke", "died"):
                since.pop(e["name"], None)
        _write_down(written, day, rows)

        asleep = {who: (day + 1 if closed else day) - d + 1 for who, d in since.items()}
        people = []
        for name, model in minds.items():
            row = (state.get("people") or {}).get(name)
            if row:
                people.append({"name": name, "model": model, "x": row[0][0], "y": row[0][1], "awake": bool(row[1]), "alive": True, "energy": round(row[2] / 100.0, 2), "asleep_days": asleep.get(name, 0)})
            elif name in seen:
                people.append({"name": name, "model": model, "x": -1, "y": -1, "awake": False, "alive": False, "energy": 0.0, "asleep_days": 0})
            else:
                continue  # not born yet
            people[-1] |= {"works": None, "inv": None, "possessed": False}
        seen |= {p["name"] for p in people}

        machines = []
        for key, row in (state.get("programs") or {}).items():
            n = int(key)
            at, has, strength, locked, *_ = (*row, 0, False)  # the first runs wrote down only where a machine stood and what it held
            machines.append({
                "id": n,
                "name": f"program {n}",
                "maker": maker.get(n, ""),
                **({"made_by": made_by[n]} if n in made_by else {}),
                "x": at[0],
                "y": at[1],
                "about": about.get(n, ""),
                "does": {k: v for k, v in does.get(n, {}).items() if v},
                "kind": _machine_kind(about.get(n, ""), does.get(n), deep[n]),
                "strength": round(float(strength), 2),
                "matter_total": round((weighed[n] if n in weighed else min(body[n], strength * BODY) if tells and 0 < strength < 10 else body[n]) / 100.0, 1),
                "energy": round(float((has or {}).get(E, 0)) / 100.0, 2),
                "locked": bool(locked),
                "builders": sorted(builders[n]),
                "deep_energy": round(deep[n], 2),
                "initial": about.get(n, "") in FIRST_ABOUTS,
                **({"custodians": custodians[n]} if custodians.get(n) else {}),
                **({"held_writings": sorted(held_writings[n])} if held_writings.get(n) else {}),
            })

        counted = _under_orders(rows, people, machines, follow) if archive.by_the_hour else {}
        where = dict(placed)
        for stand in (morning, state):  # who is gone by the end of the day is drawn where the day found them
            where |= {k: v[0] for k, v in (stand.get("people") or {}).items()} | {f"program {n}": v[0] for n, v in (stand.get("programs") or {}).items()}
            where |= {f"relay {r['id']}": (r["x"], r["y"]) for r in stand.get("relays") or ()}
        got = _pieces(day, rows, where, minds, room(_texts(rows), each))

        stores = _stores(terrain, archive.stores(day))
        raw_relays = state.get("relays")
        if raw_relays is None and day in archive.mornings:
            raw_relays = log[archive.mornings[day]].get("relays")
        if raw_relays is None:
            raw_relays = game.get("relays")
        relays = _normalize_relays(raw_relays)

        raw_anoms = state.get("anomalies")
        if raw_anoms is None and day in archive.mornings:
            raw_anoms = log[archive.mornings[day]].get("anomalies")
        anomalies = _normalize_anomalies(raw_anoms)
        steles = state.get("steles") or (log[archive.mornings[day]].get("steles") if day in archive.mornings else None) or []
        world_events = state.get("world_events") or (log[archive.mornings[day]].get("world_events") if day in archive.mornings else None) or []

        frames.append({
            "day": day,
            "people": people,
            "machines": machines,
            "stores": stores,
            **({"relays": relays} if relays else {}),
            **({"anomalies": anomalies} if anomalies else {}),
            **({"steles": steles} if steles else {}),
            **({"world_events": world_events} if world_events else {}),
            **_shown_pages(written),
            "arcs": got["arcs"],
            "arcs_total": got["arcs_total"],
            "comms": got["comms"][::-1],
            "comms_total": len(got["comms"]),
            "books": got["books"],
            "metrics": {
                **_measures(people, start),
                "hand_energy": round(hand, 1),
                "deep_energy": round(sum(deep.values()), 1),
                "machines_count": len(machines),
                "writings_lines": lines,
                "recent_transfers": got["gifts"],
                **({"energy_leaked": round(leaked, 1)} if leaked > 0 else {}),
                **({"relays_completed": relays_done} if relays_done > 0 else {}),
                **({"anomalies_discovered": sum(a["discovered"] for a in anomalies), "anomalies_activated": anomalies_act} if anomalies else {}),
                **({"compounds_made": compounds_made} if compounds_made > 0 else {}),
                **({"charters_signed": charters_signed} if charters_signed > 0 else {}),
                **({"sealed_designs": sealed_count} if sealed_count > 0 else {}),
                **({"joint_locks": sum(1 for m in machines if len(m.get("custodians") or ()) >= 2)} if any(len(m.get("custodians") or ()) >= 2 for m in machines) else {}),
                **counted,
            },
            **_alerts(radar.day(day, rows, asleep, stores)),
            **({} if closed else {"under_way": True}),
        })

    return {
        "mode": "recorded",
        "demo": bool(game.get("demo")),
        "name": game.get("name") or path.stem,
        "seed": game.get("seed"),
        "path": str(path),
        "days": [first, last],
        "about": _about(str(game.get("name") or path.stem)) or (CREWS if archive.by_the_hour else None),
        "by_the_hour": archive.by_the_hour,
        **({"think_scale": game["think_scale"]} if game.get("think_scale") is not None else {}),
        "terrain": terrain,
        "scorecard": institutions_v2.score(game, audit_limit=30) if len(log) <= SCORED_AT_ONCE else None,
        "frames": frames,
    }


class Mailbox:
    """What waits for one open page.

    Every message says how things stand altogether, so a newer one of a kind takes the place of one that still waits. A slow page
    misses nothing that still holds, and nothing piles up for it.
    """

    def __init__(self) -> None:
        self._mail: dict[str, str] = {}
        self._news = threading.Condition()

    def put(self, kind: str, message: str) -> None:
        with self._news:
            self._mail.pop(kind, None)
            self._mail[kind] = message
            self._news.notify()

    def get(self, timeout: float | None = None) -> str:
        with self._news:
            if not self._news.wait_for(lambda: self._mail, timeout):
                raise queue.Empty
            return self._mail.pop(next(iter(self._mail)))


class ConsoleEngine:
    """The demo and the run that is being followed, for all pages that are open. Safe to call from many threads.

    The demo is made when it is first asked for. ``lock`` guards it; ``_tail_lock`` guards the change from one followed run to another,
    which waits for a thread that itself may want ``lock``.
    """

    def __init__(self) -> None:
        self.lock = threading.RLock()
        self._tail_lock = threading.Lock()
        self._read_lock = threading.Lock()
        self.subscribers: list[Mailbox] = []
        self.world = None
        self.world_kind = "bare_hands"
        self.seed = DEMO_SEED
        self.start: dict[str, list[int]] = {}
        self.tiers: dict[str, str] = {}
        self.players: dict[str, Player] = {}  # of a world of the kind "crews"
        self.possessed: set[str] = set()
        self.interventions: list[dict] = []
        self.rng = random.Random(DEMO_SEED)
        self.playing = False
        self.speed = 1.0
        self.pause_for_human: bool = False
        self.awaiting_human: bool = False
        self.trouble: str | None = None
        self._tailer: console_events.LiveRunTailer | None = None
        self._tail_path: str | None = None
        self._archives: OrderedDict[str, tuple[tuple, console_archive.Archive]] = OrderedDict()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, name="demo", daemon=True)
        self._thread.start()

    # ------------------------------------------------------------------ the demo
    def _demo(self):
        """The world of the demo, begun now if nobody has asked for it before. Call it with the lock held."""
        if self.world is None:
            self.start_live()
        return self.world

    def _being(self, name: str):
        w = self._demo()
        if name not in w.people:
            raise KeyError(f"Unknown agent {name!r}")
        return w.people[name]

    def _snapshot_unlocked(self) -> dict:
        snap = _live_world_snapshot(self._demo(), self.possessed, self.interventions, pause_for_human=self.pause_for_human, awaiting_human=self.awaiting_human)
        return {**snap, "world_kind": self.world_kind, "world_label": WORLD_LABELS[self.world_kind], "playing": self.playing, "speed": self.speed, "error": self.trouble}

    def _tell_all(self) -> dict:
        """The demo as it stands now, which every open page hears of too."""
        snap = self._snapshot_unlocked()
        self._broadcast("state", snap)
        return snap

    def _human_has_pending_turn(self) -> bool:
        if not self.pause_for_human or self.world is None or not self.possessed:
            return False
        return any(p.awake and not p.gone and p.works > 0 for p in map(self.world.people.get, self.possessed) if p is not None)

    def _live_game_dict_unlocked(self) -> dict:
        w = self._demo()
        return {
            "name": f"demo-{self.world_kind}-{self.seed}-d{w.day}",
            "demo": True,
            "label": demo_label(len(w.people), w.size),
            "seed": self.seed,
            "days": w.day,
            "minds": dict.fromkeys(w.people, SCRIPT),
            "designs": {},
            "log": list(w.log),
            "interventions": list(self.interventions),
            "start": self.start,
        }

    def subscribe(self) -> Mailbox:
        q = Mailbox()
        with self.lock:
            self.subscribers.append(q)
        return q

    def unsubscribe(self, q: Mailbox) -> None:
        with self.lock:
            if q in self.subscribers:
                self.subscribers.remove(q)

    def _broadcast(self, event_name: str, payload: dict) -> None:
        open_pages = list(self.subscribers)
        if not open_pages:
            return
        msg = f"event: {event_name}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"
        for q in open_pages:
            q.put(event_name, msg)

    def start_live(
        self,
        *,
        world_kind: str = "bare_hands",
        seed: int = DEMO_SEED,
        people: int = 50,
        size: int | None = None,
    ) -> dict:
        """Begin a demo. Without ``size`` the map is as wide as it is for so many beings in the worlds that models play."""
        if world_kind not in WORLD_CLASSES:
            raise ValueError(f"no kind of world is called {world_kind!r}; there are {', '.join(WORLD_CLASSES)}")
        people = max(50, min(200, ((int(people) + 49) // 50) * 50))
        map_size = None if size is None else max(16, min(400, int(size)))
        w = WORLD_CLASSES[world_kind](int(seed), people=people, size=map_size)
        w.engineer = _offline_engineer_of_crews if isinstance(w, Crews) else _offline_engineer
        deal = handover.seats(int(seed), False, people)
        with self.lock:
            self.playing = self.awaiting_human = False
            self.trouble = None
            self.world_kind, self.seed, self.world = world_kind, int(seed), w
            self.start = {p.name: list(p.at) for p in w.people.values()}  # where the first day begins, which the log does not say
            self.tiers = {name: deal[i % len(deal)] for i, name in enumerate(w.people)}
            self.players = _crews_players(w) if isinstance(w, Crews) else {}
            self.possessed = set()
            self.interventions = []
            self.rng = random.Random(f"console:{self.seed}")
            return self._tell_all()

    def has_demo(self) -> bool:
        return self.world is not None

    def snapshot(self) -> dict:
        with self.lock:
            return self._snapshot_unlocked()

    def step_day(self) -> dict:
        with self.lock:
            self.awaiting_human = False
            w = self._demo()
            if self.players:
                _crews_day(w, self.players, self.possessed, self.rng)
            else:
                _auto_actor_day(w, self.tiers, self.possessed, self.rng)
            self.trouble = None
            return self._tell_all()

    def end_turn(self) -> dict:
        return self.step_day()

    def _playing_state(self) -> dict:
        return {"playing": self.playing, "speed": self.speed, "pause_for_human": self.pause_for_human, "awaiting_human": self.awaiting_human}

    def set_config(self, *, pause_for_human: bool | None = None) -> dict:
        with self.lock:
            if pause_for_human is not None:
                self.pause_for_human = bool(pause_for_human)
            self.awaiting_human = self._human_has_pending_turn() and (self.playing or self.awaiting_human)
            self._tell_all()
            return self._playing_state()

    def set_play(self, playing: bool, speed: float | None = None) -> dict:
        with self.lock:
            if speed is not None:
                self.speed = max(0.25, min(20.0, float(speed)))
            if not playing and self.world is None:  # nothing to stop, and no reason to begin a demo
                return self._playing_state()
            self._demo()
            self.playing = bool(playing)
            self.awaiting_human = self.playing and self._human_has_pending_turn()
            self._tell_all()
            return self._playing_state()

    def possess(self, agent: str, enabled: bool) -> dict:
        with self.lock:
            p = self._being(agent)
            (self.possessed.add if enabled else self.possessed.discard)(agent)
            self.awaiting_human = self._human_has_pending_turn() and (self.playing or self.awaiting_human)
            entry = self._enter("possess" if enabled else "release", agent, f"{'Human took control of' if enabled else 'Released'} {agent}")
            return {"snapshot": self._tell_all(), "view": self.world.view(agent) if not p.gone else f"{agent} is gone.", "entry": entry}

    def _enter(self, kind: str, target: str, result: str, **more) -> dict:
        entry = {"day": self.world.day, "ts": time.strftime("%H:%M:%S"), "kind": kind, "target": target, "result": result, **more}
        self.interventions.append(entry)
        return entry

    def agent_view(self, agent: str) -> dict:
        with self.lock:
            p = self._being(agent)
            return {"agent": agent, "possessed": agent in self.possessed, "view": self.world.view(agent) if not p.gone else f"{agent} is gone."}

    def intervene_act(self, agent: str, action: dict) -> dict:
        with self.lock:
            if self._being(agent).gone:
                raise ValueError(f"{agent} is gone")
            res = self.world.act(agent, action)  # under the same physics as everybody else
            if self.awaiting_human and not self._human_has_pending_turn():
                self.awaiting_human = False
            entry = self._enter(f"act:{action.get('do')}", agent, res, params=action)
            return {"result": res, "view": self.world.view(agent), "snapshot": self._tell_all(), "entry": entry}

    def intervene_world(self, kind: str, params: dict) -> dict:
        with self.lock:
            w = self._demo()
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
                if not 0 <= idx < len(w.stores):
                    raise ValueError(f"there is no store {idx}")
                pct = float(params.get("delta_pct", -25.0))
                st = w.stores[idx]
                delta = round(st["most"] * (pct / 100.0))
                st["left"] = max(0, min(st["most"], st["left"] + delta))
                result = f"Store #{idx} adjusted by {pct:+.0f}%, now {st['left']/100:.0f}/{st['most']/100:.0f} E"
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

            entry = self._enter(f"world:{kind}", str(params.get("target", "world")), result, params=params)
            return {"result": result, "snapshot": self._tell_all(), "entry": entry}

    def live_scorecard(self, *, audit_limit: int = 30) -> dict:
        with self.lock:
            game = self._live_game_dict_unlocked()
        return institutions_v2.score(game, audit_limit=audit_limit)

    def export_snapshot(self) -> dict:
        """Write the demo to a file that says that it is one."""
        with self.lock:
            game = self._live_game_dict_unlocked()
        sc = institutions_v2.score(game, audit_limit=30)
        LIVE_EXPORT_DIR.mkdir(parents=True, exist_ok=True)
        out_path = LIVE_EXPORT_DIR / f"{game['name']}.json"
        out_path.write_text(json.dumps({"demo": True, "game": game, "scorecard": sc}, indent=2, ensure_ascii=False) + "\n")
        return {"path": str(out_path.relative_to(ROOT) if out_path.is_relative_to(ROOT) else out_path), "scorecard": sc}

    # ------------------------------------------------------------------ histories
    def path_of(self, rec_id: str) -> Path:
        """The file of a recorded world, or of the run being followed (``tail``)."""
        if rec_id == "tail":
            with self.lock:
                tailed = self._tail_path
            if not tailed:
                raise KeyError("no run is being followed")
            return Path(tailed)
        return recording_path(rec_id)

    def archive(self, rec_id: str = "") -> console_archive.Archive:
        """All the words and days of a recorded world, of the run being followed (``tail``), or of the demo (no id)."""
        if not rec_id:
            with self.lock:
                if self.world is None:
                    raise KeyError("no demo has been started, and no id was given")
                return console_archive.Archive(self._live_game_dict_unlocked())
        path = self.path_of(rec_id)
        stamp = _stamp(path)
        with self._read_lock:  # one reads, the others wait for it, and the demo goes on meanwhile
            kept = self._archives.get(str(path))
            if kept is None or kept[0] != stamp:
                kept = (stamp, console_archive.Archive(_read(path)))
            self._archives[str(path)] = kept
            self._archives.move_to_end(str(path))
            while len(self._archives) > 2:
                self._archives.popitem(last=False)
            return kept[1]

    # ------------------------------------------------------------------ following a run
    def _resolve_tail_path(self, rec_id: str | None = None, path: str | None = None) -> Path:
        if not path:
            if not rec_id:
                raise ValueError("start_tail requires 'id' or 'path'")
            return recording_path(rec_id)
        found = (ROOT / path).resolve()
        if not any(found.is_relative_to(Path(folder).resolve()) for folder in (ROOT, hr.OUT)):
            raise ValueError("Only files inside this repository can be followed")
        if found.is_dir():
            found /= "game.json"
        if found.suffix != ".json" or not found.is_file():
            raise ValueError(f"Game file not found: {path}")
        return found

    def start_tail(
        self,
        *,
        rec_id: str | None = None,
        path: str | None = None,
        poll_interval: float = 2.0,
    ) -> dict:
        target = self._resolve_tail_path(rec_id=rec_id, path=path)
        tailer = console_events.LiveRunTailer(
            target,
            on_update=lambda payload: self._broadcast("tail", payload),
            on_error=lambda said: self._broadcast("tail_error", {"path": str(target), "error": said}),
            poll_interval=poll_interval,
        )
        with self._tail_lock:
            self._stop_tail()
            initial = tailer.poll_once()
            with self.lock:
                self._tailer, self._tail_path = tailer, str(target)
            tailer.start()
        return {
            "tailing": True,
            "path": str(target),
            "day": initial["day"] if initial else 0,
            "frames_count": initial["frames_count"] if initial else 0,
            "cost_ledger": initial["cost_ledger"] if initial else None,
        }

    def _stop_tail(self) -> str | None:
        with self.lock:
            tailer, before = self._tailer, self._tail_path
            self._tailer = self._tail_path = None
        if tailer is not None:
            tailer.stop()
        return before

    def stop_tail(self) -> dict:
        with self._tail_lock:
            return {"tailing": False, "stopped_path": self._stop_tail()}

    def close(self) -> None:
        self._stop.set()
        self.stop_tail()

    def _loop(self) -> None:
        """Plays the demo while it is to be played. A fault in the demo stops it, and every page hears why; this thread goes on."""
        while not self._stop.is_set():
            pause = 0.15
            try:
                with self.lock:
                    run = self.playing
                    if run and self._human_has_pending_turn():
                        run = False
                        if not self.awaiting_human:
                            self.awaiting_human = True
                            self._tell_all()
                if run:
                    self.step_day()
                    pause = max(0.08, 1.2 / self.speed)
            except Exception as e:  # noqa: BLE001  whatever it is, it must not end in silence
                traceback.print_exc()
                with self.lock:
                    self.playing = False
                    self.trouble = f"The demo has stopped: {type(e).__name__}: {e}"
                    self._broadcast("demo_error", {"error": self.trouble})
            self._stop.wait(pause)


# ---------------------------------------------------------------------- the list of recorded worlds
def _read(path: Path) -> dict:
    return json.loads(path.read_text())


def _stamp(path: Path) -> tuple[int, int]:
    st = path.stat()
    return st.st_mtime_ns, st.st_size


_summaries: dict[str, tuple[tuple[int, int], dict]] = {}
_listing = threading.Lock()

NAMES = re.compile(r"(?P<kind>[a-z-]+?)-(?P<seed>\d+)(?P<again>[a-z]?)(-think(?P<think>\d+))?(-of-\d+)?(-(?P<way>as-it-was|new-minds|no-notes|both)-from-(?P<day>\d+))?")
KINDS = {  # the names that the runners give: anything_run.py, industry_run.py, handover.py
    "grown": "Beings place machines and write their programs. The first of the long worlds",
    "industry": "Ore and sand have to be smelted, and every kind of machine needs certain matter",
    "anything": "A machine can be made of anything that would work",
    "written": "What is written on solid things stays there for others to read",
    "recorded": "Everybody keeps a private and a public book",
    "shared": "All places of a region draw on one store of energy",
    "apart": "Every deep place has a store of energy of its own",
    "live-shared": "All places of a region draw on one store of energy, and the day has hours",
    "live-apart": "Every deep place has a store of energy of its own, and the day has hours",
    "free-live-shared": "Words cost nothing and reach everywhere. Regions share stores of energy, and the day has hours",
    "bare-free-live-shared": "Words cost nothing and reach everywhere, and hands get less energy out of the ground",
    "crews-bare-free-live-shared": CREWS,
    "relays-crews-bare-free-live-shared": RELAYS,
    "open-world": OPEN_WORLD,
}
WAYS = {
    "as-it-was": "with nothing changed",
    "new-minds": "with another model in every seat",
    "no-notes": "with everybody's notes gone",
    "both": "with another model in every seat and all notes gone",
}


def _about(name: str) -> str | None:
    """One line on what kind of world it is, from the name its runner gave it; None for a name that says nothing."""
    m = NAMES.fullmatch(name)
    if not m or m["kind"] not in KINDS:
        return None
    if m["way"]:
        return f"World {m['kind']}-{m['seed']} from day {m['day']} on, {WAYS[m['way']]}"
    again = f". Another start of world {m['seed']}" if m["again"] else ""
    think = f". Thinking cost {int(m['think'])}%" if m["think"] else ""
    return KINDS[m["kind"]] + again + think


def _summary(path: Path) -> dict:
    """What the list says of a history. The events are counted in the raw text, which is much faster than reading them.

    In a text inside the file every quotation mark has a backslash, so that ``"kind":"look"`` stands only where an event begins.
    """
    raw = path.read_bytes()
    cut = raw.find(b'"log":')
    try:
        head = json.loads(raw[:cut] + b'"log":[]}')
    except ValueError:  # the log does not stand last
        head = json.loads(raw)
    gap = b" " if b'"kind": "' in raw else b""
    n = {k: raw.count(b'"kind":' + gap + b'"' + k.encode() + b'"') for k in ("day", "look", "gather", "say", "book", "wrote", "born", "arrival", "orders", "ways")}
    name = str(head.get("name") or path.stem)
    return {
        "name": name,
        "days": n["day"],
        "beings": len(head.get("minds") or {}) - n["born"] - n["arrival"],  # who was there at the beginning
        "models": n["look"] > 0 and not head.get("demo"),
        "books": n["book"] > 0,
        "pages": n["wrote"] > 0,
        "about": _about(name) or (CREWS if n["orders"] or n["ways"] else None),
        "seed": head.get("seed"),
        "same": (name, head.get("seed"), *n.values()),
    }


def _summary_of(path: Path) -> dict | None:
    """The summary of a file, made anew only when the file has changed; None for one that cannot be read, or is being written."""
    try:
        stamp = _stamp(path)
        kept = _summaries.get(str(path))
        if kept is None or kept[0] != stamp:
            kept = _summaries[str(path)] = (stamp, _summary(path))
        return {**kept[1], "path": str(path), "size_mb": round(stamp[1] / 1e6, 2), "mtime": stamp[0] / 1e9}
    except (OSError, ValueError, AttributeError):
        return None


_dates: dict[str, tuple[frozenset, dict[str, int]]] = {}


def _committed_on(paths: list[Path]) -> dict[str, int]:
    """When each file came into the repository. A checkout gives all files the same time, so git is asked, once."""
    if not paths:
        return {}
    folder, names = paths[0].parent, frozenset(p.name for p in paths)
    if str(folder) not in _dates or _dates[str(folder)][0] != names:
        found: dict[str, int] = {}
        try:
            said = subprocess.run(["git", "log", "--diff-filter=A", "--name-only", "--format=@%ct", "--", "."], cwd=folder, capture_output=True, text=True, timeout=10, check=True).stdout
            when = 0
            for line in said.splitlines():
                if line.startswith("@"):
                    when = int(line[1:])
                elif line:
                    found.setdefault(Path(line).name, when)
        except (OSError, subprocess.SubprocessError, ValueError):
            pass
        _dates[str(folder)] = (names, found)
    return _dates[str(folder)][1]


def list_recordings() -> list[dict]:
    """All recorded worlds and runs: those that go on now, then the committed ones, then the others, the newest first in each."""
    with _listing:
        rows, have = [], set()
        files = sorted(WHOLE_DIR.glob("*.json")) if WHOLE_DIR.exists() else []
        dates = _committed_on(files)
        for p in files:
            s = _summary_of(p)
            if s:
                have.add(s["same"])
                rows.append({"id": p.stem, "label": p.stem, "source": "committed", "running": False, "when": dates.get(p.name, s["mtime"]), **s})
        for gp in sorted(hr.OUT.glob("sandbox-*/game.json")) if hr.OUT.exists() else []:
            s = _summary_of(gp)
            if s is None or s["same"] in have:
                continue
            runs = time.time() - s["mtime"] < RUNNING
            name = gp.parent.name.removeprefix("sandbox-")
            rows.append({"id": f"live:{gp.parent.name}", "label": f"{name} ({'running' if runs else 'on this computer'})", "source": "running" if runs else "local", "running": runs, "when": s["mtime"], **s})
    order = {"running": 0, "committed": 1, "local": 2}
    rows.sort(key=lambda r: (order[r["source"]], -r["when"], -(r["seed"] or 0), r["id"]))
    return [{k: v for k, v in r.items() if k not in ("same", "mtime", "when")} for r in rows]


def default_recording(rows: list[dict]) -> str | None:
    """The world the page opens on: the newest committed one that models played and that has the most of what there is to read."""
    played = [r for r in rows if r["source"] == "committed" and r["models"]]
    full = [r for r in played if r["books"] and r["pages"]]
    return next((r["id"] for r in full or played or rows), None)


def recording_path(rec_id: str) -> Path:
    """Where a recorded world lies. The id names a file in one of two folders and cannot lead out of them."""
    live = rec_id.startswith("live:")
    folder, name = (hr.OUT, rec_id.removeprefix("live:")) if live else (WHOLE_DIR, rec_id)
    path = folder / name / "game.json" if live else folder / f"{name}.json"
    if not name or "/" in name or "\\" in name or name.startswith(".") or not path.is_file():
        raise KeyError(f"no recorded world called {rec_id!r}")
    return path


class Packed:
    """Compiled worlds as they go over the wire, so that each is compiled once, however many pages ask and however often."""

    def __init__(self, make: Callable[[Path], dict], most: int = 8) -> None:
        self._make, self._most = make, most
        self._kept: OrderedDict[str, tuple[tuple, bytes]] = OrderedDict()
        self._lock = threading.Lock()
        self._making: dict[str, threading.Lock] = {}

    def get(self, path: Path) -> bytes:
        key = str(path)
        with self._lock:
            mine = self._making.setdefault(key, threading.Lock())
        with mine:
            stamp = _stamp(path)
            kept = self._kept.get(key)
            if kept is None or kept[0] != stamp:
                kept = (stamp, gzip.compress(json.dumps(self._make(path), ensure_ascii=False, separators=(",", ":")).encode(), 3))
            with self._lock:
                self._kept[key] = kept
                self._kept.move_to_end(key)
                while len(self._kept) > self._most:
                    self._kept.popitem(last=False)
            return kept[1]


def make_handler(engine: ConsoleEngine):
    worlds = Packed(lambda path: build_recorded_payload(path))
    cards = Packed(lambda path: institutions_v2.score(_read(path), audit_limit=30))

    class Handler(BaseHTTPRequestHandler):
        worlds_packed = worlds

        def log_message(self, fmt, *args):  # quiet logs
            pass

        def _send(self, body: bytes, kind: str, *, status: int = HTTPStatus.OK, packed: bool = False, cache: str = "no-store") -> None:
            takes = "gzip" in (self.headers.get("Accept-Encoding") or "")
            if packed and not takes:
                body, packed = gzip.decompress(body), False
            elif takes and not packed and len(body) > 4000 and kind.startswith("application/json"):
                body, packed = gzip.compress(body, 3), True
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Cache-Control", cache)
            if packed:
                self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_json(self, data: dict | list, status: int = HTTPStatus.OK) -> None:
            self._send(json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8", status=status)

        def _read_json(self) -> dict:
            n = int(self.headers.get("Content-Length") or 0)
            if n <= 0:
                return {}
            body = json.loads(self.rfile.read(min(n, 1_000_000)).decode())
            if not isinstance(body, dict):
                raise TypeError("a JSON object is expected")
            return body

        def _answer(self, give: Callable[[], None], unknown: int) -> None:
            """Answer a request, and say what went wrong if something does."""
            try:
                give()
            except (BrokenPipeError, ConnectionResetError):
                pass  # the page has gone
            except KeyError as e:
                self._send_json({"error": str(e.args[0]) if e.args else "not found"}, unknown)
            except (ValueError, TypeError) as e:
                self._send_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
            except Exception as e:  # noqa: BLE001  the page must hear of it, whatever it is
                traceback.print_exc()
                self._send_json({"error": f"{type(e).__name__}: {e}"}, HTTPStatus.INTERNAL_SERVER_ERROR)

        def do_GET(self) -> None:
            self._answer(self._get, HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:
            self._answer(self._post, HTTPStatus.BAD_REQUEST)

        def _get(self) -> None:
            parsed = urlparse(self.path)
            p = parsed.path
            asked = {k: v[0] for k, v in parse_qs(parsed.query).items()}

            if p in ("/", "/index.html", "/console.html"):
                self._send(DASHBOARD_HTML.read_bytes(), "text/html; charset=utf-8")
            elif p == "/world_lab" or p.startswith("/world_lab/"):
                self._static(p)
            elif p == "/api/health":
                self._send_json({"ok": True})
            elif p == "/api/recordings":
                rows = list_recordings()
                self._send_json({"recordings": rows, "default": default_recording(rows), "worlds": WORLD_LABELS})
            elif p == "/api/recording":
                self._send(worlds.get(engine.path_of(asked.get("id", ""))), "application/json; charset=utf-8", packed=True)
            elif p == "/api/scorecard":
                self._send(cards.get(engine.path_of(asked.get("id", ""))), "application/json; charset=utf-8", packed=True)
            elif p.startswith("/api/archive/"):
                self._send_json(console_archive.answer(engine.archive(asked.get("id", "")), p.removeprefix("/api/archive/"), asked))
            elif p == "/api/live/state":
                self._send_json(engine.snapshot())
            elif p == "/api/live/scorecard":
                self._send_json(engine.live_scorecard())
            elif p == "/api/live/view":
                self._send_json(engine.agent_view(asked.get("agent", "")))
            elif p == "/api/events":
                self._events()
            else:
                raise KeyError(f"Not found: {p}")

        def _static(self, p: str) -> None:
            rel = unquote(p.removeprefix("/world_lab").removeprefix("/"))
            if not rel or rel.endswith("/"):
                rel = f"{rel}index.html"
            base = WORLD_LAB_DIR.resolve()
            target = (base / rel).resolve()
            if not target.is_relative_to(base):
                self._send_json({"error": "Forbidden"}, HTTPStatus.FORBIDDEN)
            elif not target.is_file():
                raise KeyError(f"Not found: {p}")
            else:
                self._send(target.read_bytes(), STATIC_MIME_TYPES.get(target.suffix.lower(), "application/octet-stream"), cache="no-cache")

        def _events(self) -> None:
            """News as they come: ``state`` of the demo, ``tail`` of the followed run, and what went wrong with either."""
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.end_headers()
            q = engine.subscribe()
            try:
                if engine.has_demo():
                    self.wfile.write(f"event: state\ndata: {json.dumps(engine.snapshot(), ensure_ascii=False)}\n\n".encode())
                self.wfile.write(b": open\n\n")
                self.wfile.flush()
                while True:
                    try:
                        self.wfile.write(q.get(timeout=15.0).encode())
                    except queue.Empty:
                        self.wfile.write(b": keepalive\n\n")
                    self.wfile.flush()
            except OSError:
                pass  # the page has gone
            finally:
                engine.unsubscribe(q)

        def _post(self) -> None:
            p = urlparse(self.path).path
            body = self._read_json()
            if p == "/api/live/start":
                size = body.get("size")
                out = engine.start_live(
                    world_kind=body.get("world_kind", "bare_hands"),
                    seed=int(body.get("seed", DEMO_SEED)),
                    people=int(body.get("people", 50)),
                    size=None if size in (None, "", 0, "auto", "natural") else int(size),
                )
            elif p == "/api/live/step":
                out = engine.step_day()
            elif p == "/api/live/play":
                out = engine.set_play(True, body.get("speed"))
            elif p == "/api/live/pause":
                out = engine.set_play(False)
            elif p == "/api/live/config":
                out = engine.set_config(pause_for_human=body.get("pause_for_human"))
            elif p == "/api/live/end-turn":
                out = engine.end_turn()
            elif p == "/api/tail/start":
                out = engine.start_tail(rec_id=body.get("id"), path=body.get("path"))
            elif p == "/api/tail/stop":
                out = engine.stop_tail()
            elif p == "/api/intervene/possess":
                out = engine.possess(str(body["agent"]), bool(body.get("enabled", True)))
            elif p == "/api/intervene/act":
                out = engine.intervene_act(str(body["agent"]), dict(body["action"]))
            elif p == "/api/intervene/world":
                out = engine.intervene_world(str(body["kind"]), dict(body.get("params") or {}))
            elif p == "/api/intervene/export":
                out = engine.export_snapshot()
            else:
                self._send_json({"error": f"Not found: {p}"}, HTTPStatus.NOT_FOUND)
                return
            self._send_json(out)

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--host", default="127.0.0.1", help="the address to listen on; any other than 127.0.0.1 lets others on your network read and steer everything here")
    parser.add_argument("--port", type=int, default=8777)
    parser.add_argument("--no-browser", action="store_true")
    a = parser.parse_args()

    engine = ConsoleEngine()
    handler = make_handler(engine)
    srv = ThreadingHTTPServer((a.host, a.port), handler)
    url = f"http://{'127.0.0.1' if a.host in ('0.0.0.0', '::', '') else a.host}:{a.port}/"
    print(f"WORLD LAB: {url}  (Ctrl-C to stop)", flush=True)
    if a.host not in ("127.0.0.1", "localhost", "::1"):
        print(f"It listens on {a.host}: everybody who reaches this address can read the worlds and steer the demo.", flush=True)

    def warm() -> None:
        """Have the world ready on which the page opens, before the page asks."""
        try:
            first = default_recording(list_recordings())
            if first:
                handler.worlds_packed.get(recording_path(first))
        except (OSError, ValueError, KeyError):
            traceback.print_exc()

    threading.Thread(target=warm, name="warm", daemon=True).start()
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
