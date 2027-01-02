"""Read-only validation of complete whole_record.plain exports.

python -m scripts.swarm.native.validate_replay outputs/native/whole/open-2101.json

Check structured fields and conspicuous text markers, then exercise the WORLD LAB
/api/recording packer. In-world private books are intentionally in plain records.
This screen cannot certify the meaning of arbitrary prose, code or encoded blobs.
Never print source strings, provider data or parser exceptions.
"""
import argparse
import gzip
import json
import math
import re
from collections import Counter
from hashlib import sha256
from pathlib import Path

from scripts.swarm.native import console
from scripts.swarm.native.console_archive import AT_DAWN

REQUIRED = {"name", "seed", "days", "models", "minds", "designs", "log"}
BEFORE = {"asleep", "woke", "died", "lock fell", "co_lock_pruned"}
FORBIDDEN = re.compile(
    r"think(?:ing)?|thoughts?|reasoning|chainofthought|cot|provider|routing|route|"
    r"api(?:key|url|base|endpoint|token|secret|provider|call|response|request)?|"
    r"billing|billed|costs?|pricing|price|usd|tokens?|usage|secret|key|authorization|"
    r"raw(?:reply|response|answer|completion|prompt|request)|prompt|completion|"
    r"endpoint|baseurl|headers|credentials|panel|backend|requestid|responseid|"
    r"raw|reply|replies|response|request|private|openrouter|auth|logprobs|trace|charges?|credits?|spend|expenses?|rationale"
)
MARKER = re.compile(
    r"sk-(?:or-v1-)?[a-z0-9_-]{16,}|bearer\s+\S{12,}|<\s*/?(?:think|thinking|reasoning)>|"
    r"https?://[^\s/]*(?:openrouter\.ai|api\.openai\.com|api\.anthropic\.com)|"
    r"""["'](?:think|reasoning|provider|cost|tokens|billing|api[_-]?key|raw_reply)["']\s*:""",
    re.IGNORECASE,
)


class Invalid(ValueError):
    """Fixed diagnostic only, never raw evidence."""


def require(condition, label):
    if not condition:
        raise Invalid(label)


def unique(pairs):
    mapping = dict(pairs)
    require(len(mapping) == len(pairs), "duplicate-key")
    return mapping


def screen(value, depth=0, book=False):
    if isinstance(value, dict):
        for key, child in value.items():
            require(not MARKER.search(key), "sensitive-marker")
            flat = re.sub("[^a-z0-9]", "", key.lower())
            parts = re.sub(r"([a-z])([A-Z])", r"\1_\2", key).lower()
            words = re.split("[^a-z0-9]+", parts)
            if key == "private" and book and isinstance(child, str):
                pass
            elif depth == 0 and key == "think_scale":
                require(type(child) in (float, int) and child >= 0, "think-scale")
            else:
                require("private" not in words and flat != "private", "private-field")
                require(not any(FORBIDDEN.fullmatch(k) for k in [flat, *words]), "sensitive-field")
            if depth == 0 and key == "log":
                require(isinstance(child, list), "log")
                for event in child:
                    require(isinstance(event, dict), "event")
                    screen(event, depth + 1, event.get("kind") in ("book", "added to book"))
            else:
                screen(child, depth + 1)
    elif isinstance(value, list):
        for child in value:
            screen(child, depth + 1)
    elif isinstance(value, str):
        require(not MARKER.search(value), "sensitive-marker")
    elif isinstance(value, float):
        require(math.isfinite(value), "nonfinite")


def validate(game):
    """Return dawn states keyed by day, without sorting or changing events."""
    require(isinstance(game, dict) and REQUIRED <= game.keys() <= REQUIRED | {"think_scale"}, "root")
    screen(game)
    n, minds, log = game["days"], game["minds"], game["log"]
    require(type(n) is int and 0 < n <= len(log) and type(game["seed"]) is int, "horizon")
    require(isinstance(game["name"], str) and game["name"] and isinstance(game["designs"], dict), "metadata")
    require(isinstance(minds, dict) and minds and all(isinstance(m, str) and m for m in minds.values()), "minds")
    require(all(re.fullmatch(r"[a-zA-Z0-9._-]+", alias) for alias in minds.values()), "model-alias")
    require(isinstance(game["models"], dict) and all(type(v) is int for v in game["models"].values())
            and game["models"] == dict(Counter(minds.values())), "models")
    entrants = {e.get("name") for e in log if e.get("kind") in ("born", "arrival")}
    require(entrants <= minds.keys(), "entrant")
    living = set(minds) - entrants
    seen = set(living)
    snapshots, arrivals = {}, set()
    previous = 1
    hourly = any("hour" in row for row in log)
    for i, event in enumerate(log):
        day, kind, hour = event.get("day"), event.get("kind"), event.get("hour", 0)
        require(type(day) is int and previous <= day <= min(n + 1, previous + 1)
                and (i or day == 1), "day-order")
        require(isinstance(kind, str) and kind, "kind")
        require(type(hour) in (int, float) and 0 <= hour <= 24, "hour")
        require(not hourly or "hour" in event, "missing-hour")
        previous = day
        if kind == "day":
            require(day == len(snapshots) + 2, "dawn-order")
            people = event.get("people")
            require(isinstance(people, dict) and isinstance(event.get("programs"), dict), "snapshot")
            for row in people.values():
                require(isinstance(row, list) and len(row) >= 3 and isinstance(row[0], list)
                        and len(row[0]) == 2 and all(type(x) is int for x in row[0])
                        and row[1] in (0, 1) and type(row[2]) is int and row[2] >= 0, "person")
            # Open World refreshes the snapshot after logging same-dawn arrivals.
            require(not arrivals and living <= people.keys(), "missing-person")
            arrivals = set(people) - living
            snapshots[day] = event
            continue
        if day > 1 and day not in snapshots:
            require(kind in BEFORE, "before-dawn")
        elif day == n + 1:
            require(kind in AT_DAWN, "after-horizon")
        if kind in ("born", "arrival"):
            name = event.get("name")
            require(name not in seen, "duplicate-entrant")
            if kind == "arrival":
                require(name in arrivals and name in snapshots[day]["people"], "missing-arrival")
                arrivals.remove(name)
            seen.add(name)
            living.add(name)
        elif kind == "died":
            require(event.get("name") in living, "death")
            living.remove(event["name"])
    require(len(snapshots) == n and not arrivals, "incomplete-dawns")
    return snapshots


def check(path):
    raw = path.read_bytes()
    game = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    dawns = validate(game)
    # Identical serializer to make_handler's GET /api/recording. No server, demo or model run.
    if path.resolve().parent == console.WHOLE_DIR.resolve():
        require(console.recording_path(path.stem).resolve() == path.resolve(), "recording-id")
    packed = console.Packed(console.build_recorded_payload).get(path)
    require(path.read_bytes() == raw, "source-changed")
    data = json.loads(gzip.decompress(packed))
    require(data["mode"] == "recorded" and data["seed"] == game["seed"]
            and data["days"] == [1, game["days"]] and len(data["frames"]) == len(dawns), "payload")
    for day, frame in enumerate(data["frames"], 1):
        require(frame["day"] == day and not frame.get("under_way"), "frame-order")
        people = dawns[day + 1]["people"]
        rows = frame["people"]
        require(len(rows) == len({p["name"] for p in rows}), "duplicate-person")
        actual = {p["name"]: ([p["x"], p["y"]], p["awake"], p["energy"]) for p in rows if p["alive"]}
        expected = {name: (row[0], bool(row[1]), row[2] / 100) for name, row in people.items()}
        require(actual == expected, "frame-people")
    return {"ok": True, "sha256": sha256(raw).hexdigest(), "events": len(game["log"]),
            "frames": len(dawns), "minds": len(game["minds"]),
            "book_private_fields": sum("private" in e for e in game["log"]),
            "terrain_known": bool(data["terrain"].get("known"))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", type=Path, nargs="+")
    failed = False
    for index, path in enumerate(parser.parse_args().paths, 1):
        try:
            result = check(path)
        except Invalid as exc:
            result = {"ok": False, "error": str(exc)}
        except Exception:  # noqa: BLE001 - decoder and console exceptions can contain private text
            result = {"ok": False, "error": "parse-or-load"}
        print(json.dumps({"input": index, **result}))
        failed |= not result["ok"]
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
