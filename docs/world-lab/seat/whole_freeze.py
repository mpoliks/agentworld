"""Audit plain growth events only. No engine execution or checkpoint decoding."""
import argparse
import hashlib
import json
import random
import re
import subprocess
from collections import defaultdict
from pathlib import Path

from whole_endpoint import cohort, validate_log

ENGINE = "89755a9837f438ad1e5ebd1c821467cd6f8f9472"
BASE = Path(__file__).resolve().parent
ACTION = re.compile(r"^(gather|make|move|force|guard|pick up): ")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=BASE)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def founders(seed):
    source = git("show", ENGINE + ":scripts/swarm/native/world.py")
    names = json.loads(next(line[8:] for line in source.splitlines() if line.startswith(b"NAMES = ")))
    random.Random(seed).shuffle(names)
    return [names.pop() for _ in range(50)]


def audit(rows, initial):
    require(len(set(initial)) == 50, "invalid founder roster")
    validate_log(rows, 41)
    alive = set(initial)
    known = set(alive)
    awake = set(alive)
    machines = set()
    made = 0
    builders = defaultdict(set)
    nights = defaultdict(set)
    first = set()
    for r in rows:
        day, kind = r["day"], r["kind"]
        if kind == "look" and r["look"] == 1:
            require(r["by"] in awake and r["by"] not in first, "unexpected opening look")
            first.add(r["by"])
        elif kind == "born":
            name = r["name"]
            require(r["by"] in alive and name not in known and not name.startswith("program "), "bad birth")
            alive.add(name)
            known.add(name)
        elif kind in ("merged", "died"):
            alive.remove(r["name"])
        elif kind == "day":
            require(awake and first == awake, "absent or incomplete opening looks")
            first.clear()
            require(set(r["people"]) == alive, "being census mismatch")
            require(set(r["programs"]) == {str(i) for i in machines}, "machine census mismatch")
            awake = set()
            for name, state in r["people"].items():
                require(type(state[1]) is int and state[1] in (0, 1), "invalid wake state")
                if state[1]:
                    awake.add(name)
        elif kind in ("program", "removed", "broken", "build", "ran"):
            i = r["number"]
            require(type(i) is int and i > 0, "invalid machine")
            if kind == "program":
                made += 1
                require(i == made, "nonsequential machine ID")
                machines.add(i)
                continue
            require(i in machines, "unknown machine")
            if kind in ("removed", "broken"):
                machines.remove(i)
            elif kind == "build":
                actor, units = r["by"], r["units"]
                require(type(units) is int and units >= 0, "invalid build size")
                if actor in alive:
                    if units > 0:
                        builders[i].add(actor)
                else:
                    require(actor in {f"program {n}" for n in machines}, "unknown contributor")
            elif kind == "ran":
                require(type(r["did"]) is list and all(type(x) is str for x in r["did"]), "invalid actions")
                if day >= 36 and any(ACTION.match(x) for x in r["did"]):
                    nights[i].add(day)
    evidence = []
    for i in sorted(machines):
        strength = rows[-1]["programs"][str(i)][2]
        require(type(strength) is int and 0 <= strength <= 3, "invalid strength")
        if strength and len(builders[i]) >= 2 and nights[i]:
            evidence.append(dict(number=i, strength=strength, being_builders=len(builders[i]),
                                 active_nights=sorted(nights[i])))
    ids = [row["number"] for row in evidence]
    require(ids == sorted(cohort(rows, known)), "independent denominator mismatch")
    return dict(morning=41, eligible_ids=ids, denominator=len(ids), evidence=evidence,
                status="eligible" if ids else "undefined-empty", awake=len(awake))


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON key")
    return result


def freeze(revision, path, seed):
    require(re.fullmatch("[0-9a-f]{40}", revision) and 1201 <= seed <= 1208, "invalid source")
    require(path.endswith(".json") and ".." not in path and ":" not in path, "plain growth JSON required")
    git("merge-base", "--is-ancestor", ENGINE, revision)
    git("merge-base", "--is-ancestor", revision, "origin/main")
    raw = git("show", revision + ":" + path)
    data = json.loads(raw, object_pairs_hook=unique)
    require(data["seed"] == seed and data["name"] == f"grown-{seed}", "wrong growth history")
    result = audit(data["log"], founders(seed))
    return dict(engine=ENGINE, revision=revision, path=path, seed=seed, sha256=sha(raw),
                tools={p: sha((BASE / p).read_bytes()) for p in ("whole_freeze.py", "whole_endpoint.py")},
                **result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision")
    parser.add_argument("path")
    parser.add_argument("--seed", type=int, default=1201)
    args = parser.parse_args()
    print(json.dumps(freeze(args.revision, args.path, args.seed), indent=2))
