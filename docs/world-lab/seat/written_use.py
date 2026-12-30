"""Descriptive energy use in Written 1401 before the books. No engine execution."""
import json
import subprocess
from collections import Counter

revision = "c7df3faa3f0f3d420709901ceda596a71fa00170"
path = revision + ":outputs/native/whole/written-1401.json"
rows = json.loads(subprocess.check_output(["git", "show", path]))["log"]
days = {r["day"]: r for r in rows if r["kind"] == "day"}
withdrawals = {(r["day"], r["by"]) for r in rows if r["kind"] == "take"
               and r["what"] == "energy" and r["units"] > 0 and r["of"].startswith("program ")}
cases = []
for day in range(2, 121):
    for name, (pos, awake, energy, _) in days[day]["people"].items():
        if not awake or energy >= 300:
            continue
        reachable = any(not z[3] and z[1].get("energy", 0) >= 300
                        and max(abs(a - b) for a, b in zip(pos, z[0])) <= 2
                        for z in days[day]["programs"].values())
        if reachable:
            cases.append((name, (day, name) in withdrawals, not days[day + 1]["people"][name][1], energy))

users = {n for n, take, _, _ in cases if take}
others = {n for n, take, _, _ in cases if not take}
print("participants, both states", len(users | others), len(users & others))
for label, cohort in [("all", users | others), ("both", users & others)]:
    group = [r for r in cases if r[0] in cohort]
    print(label, "withdrawal, asleep", Counter((take, asleep) for _, take, asleep, _ in group))
    for state in (True, False):
        group_counts = Counter(n for n, take, _, _ in group if take == state)
        print(state, "distinct, largest contribution", len(group_counts), max(group_counts.values(), default=0))

def sleep_rate(name, state):
    outcomes = [asleep for n, take, asleep, _ in cases if n == name and take == state]
    return sum(outcomes) / len(outcomes)


print("within-participant differences", sorted(sleep_rate(n, True) - sleep_rate(n, False)
                                              for n in users & others))
