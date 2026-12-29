"""Public log only. Run from this directory. No world imports."""
from collections import Counter
import json
import subprocess

source = "92124b1:outputs/native/whole/anything-1401.json"
rows = json.loads(subprocess.check_output(["git", "show", source]))["log"]
days = {r["day"]: r for r in rows if r["kind"] == "day"}
assert sorted(days) == list(range(2, 42))
for d in (15, 16, 25, 26, 40, 41):
    p = days[d]["people"]
    print("morning, awake, living", d, sum(v[1] for v in p.values()), len(p))

people = {r["name"] for r in rows if r["kind"] == "began"}
assert len(people) == 50
gifts = [r for r in rows if r["kind"] == "give" and {r["by"], r["to"]} <= people]
for window in (0, 1, 2, 3):
    used, goods, parties = set(), Counter(), set()
    for i, a in enumerate(gifts):
        if i in used:
            continue
        for j in range(i+1, len(gifts)):
            b = gifts[j]
            if b["day"] > a["day"] + window:
                break
            if (j not in used and a["what"] != b["what"] and
                    (a["to"], a["by"]) == (b["by"], b["to"])):
                used.update([i, j])
                goods[tuple(sorted([a["what"], b["what"]]))] += 1
                parties.update([a["by"], a["to"]])
                break
    print("window, pairs, parties, energy-salt", window, len(used)//2, len(parties), goods["energy","salt"])

built = [r for r in rows if r["kind"] == "build"]
print("built, ever positive", len({r["number"] for r in built}), len({r["number"] for r in built if r["strength"]}))
assert all(r["number"] > 6 for r in built)
last = days[41]["programs"]
print("inherited strength", [last[str(n)][2] for n in range(1,7)])
print("new positive", sum(v[2]>0 for n,v in last.items() if int(n)>6))
print("pump failed openings, energy", sum(r["kind"]=="open" and r["number"]==4 and not r["good"] for r in rows), last["4"][1]["energy"]/100)
for start in (1,31):
    energy = Counter()
    for r in rows:
        if start <= r["day"] < start+10 and (r["kind"]=="burn" or
                (r["kind"]=="gather" and r["what"]=="energy")):
            group = "hand" if r["by"] in people else "inherited" if int(r["by"].split()[1])<=6 else "new"
            energy[group] += r["got"]
    total = sum(energy.values())
    print("first day, gross energy, machine share", start, {k:v/100 for k,v in energy.items()}, (total-energy["hand"])/total)
