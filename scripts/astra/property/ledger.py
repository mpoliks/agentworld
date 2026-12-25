"""Read completed Sandbox JSON as data only. Do not copy speech, code, or lock words."""

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path


def ledger(game):
    machines = {}
    roster = set(game["minds"])
    previous = 0
    for index, e in enumerate(game["log"]):
        day, kind, actor = e["day"], e["kind"], e.get("by")
        if day < previous:
            raise ValueError("out of order")
        previous = day
        if kind == "program":
            m = f"program {e['number']}"
            if m in machines:
                raise ValueError("duplicate machine")
            machines[m] = {
                "maker": actor,
                "matter": defaultdict(Counter),
                "in": Counter(),
                "out": Counter(),
                "events": [],
                "locks_by": Counter(),
                "status": False,
            }
            continue
        if kind in ("build", "lock", "lock fell", "open"):
            m = f"program {e['number']}"
            z = machines[m]
            if kind == "build":
                z["matter"][actor][e["what"]] += e["units"]
            if kind == "lock":
                z["status"] = e["on"]
                if e["on"]:
                    z["locks_by"][actor] += 1
            if kind == "lock fell":
                z["status"] = False
            tag = ("open_ok" if e["good"] else "open_failed") if kind == "open" else kind
            z["events"].append([index, day, tag, actor, z["status"]])
        if kind == "refused":
            match = re.fullmatch(
                r"(program [0-9]+) is locked, and you have not opened it today", e.get("why", "")
            )
            if match:
                z = machines[match[1]]
                z["events"].append([index, day, "denied", actor, z["status"], e["what"]])
        if kind not in ("take", "give") or e["what"] != "energy":
            continue
        source, dest = (e["of"], actor) if kind == "take" else (actor, e["to"])
        for m, direction, party in ((source, "out", dest), (dest, "in", source)):
            if m not in machines:
                continue
            z = machines[m]
            n = e["units"]
            if type(n) is not int or n < 0:
                raise ValueError("invalid amount")
            prior = z["in"][party] > 0
            z[direction][party] += n
            z["events"].append(
                [
                    index,
                    day,
                    kind,
                    party,
                    z["status"],
                    direction,
                    n,
                    party == z["maker"],
                    party in z["matter"],
                    prior,
                ]
            )
    for z in machines.values():
        actors = sorted(roster | set(z["out"]) | set(z["in"]) | set(z["matter"]) | {z["maker"]})
        z["net_energy"] = {a: z["out"][a] - z["in"][a] for a in actors}
        total = sum(z["out"].values())
        z["gross_receipt_hhi"] = sum((n / total) ** 2 for n in z["out"].values()) if total else None
    return machines


if __name__ == "__main__":
    print(json.dumps(ledger(json.loads(Path(sys.argv[1]).read_text())), indent=2))
