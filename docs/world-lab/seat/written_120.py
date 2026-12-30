"""Written 1401. Read only the published JSON. Separate sleep from last opportunity."""
import json
import subprocess
from collections import Counter


def events(rev):
    path = rev + ":outputs/native/whole/written-1401.json"
    return json.loads(subprocess.check_output(["git", "show", path]))["log"]


rows = events("c7df3faa3f0f3d420709901ceda596a71fa00170")
old = events("99174ec")
assert rows[:len(old)] == old and old[-1]["day"] == 82
snap = {r["day"]: r for r in rows if r["kind"] == "day"}
assert [r["day"] for r in rows if r["kind"] == "day"] == list(range(2, 124))
assert [r["day"] for r in rows if r["kind"] == "books begin"] == [121]
window = [r for r in rows if 81 <= r["day"] <= 120]
deaths = [r for r in rows if r["kind"] == "died" and 82 <= r["day"] <= 121]
assert set(snap[81]["people"]) - set(snap[121]["people"]) == {r["name"] for r in deaths}


def nearest(day, name, awake):
    pos, state, *_ = snap[day]["people"][name]
    assert state == awake
    return min((max(abs(a - b) for a, b in zip(pos, z[0]))
                for z in snap[day]["programs"].values()
                if not z[3] and z[1].get("energy", 0) >= 500), default=float("inf"))


pairs = []
for death in deaths:
    name = death["name"]
    day = max(r["day"] for r in rows if r["kind"] == "asleep"
              and r["name"] == name and r["day"] < death["day"])
    assert all(not snap[t]["people"][name][1] for t in range(day, death["day"]))
    pairs.append((day, nearest(day - 1, name, True), nearest(day, name, False)))
print("deaths, sleep before 81", len(pairs), sum(d < 81 for d, _, _ in pairs))
for group in [pairs, [p for p in pairs if p[0] >= 82]]:
    for index in (1, 2):
        print("n, column, cumulative within 2/4/6", len(group), index,
              [sum(p[index] <= radius for p in group) for radius in (2, 4, 6)])

c = Counter()
for r in window:
    k = r["kind"]
    if k == "burn" or (k == "gather" and r["what"] == "energy"):
        c["machine" if r["by"].startswith("program ") else "hand"] += r["got"]
    elif (k == "take" and r["what"] == "energy" and r["of"].startswith("program ")
          and not r["by"].startswith("program ")):
        c["withdrawn"] += r["units"]
print("energy", {k: v / 100 for k, v in c.items()}, c["machine"] / (c["machine"] + c["hand"]))
p = snap[121]["people"]
print("living, awake, held, stored", len(p), sum(a[1] for a in p.values()),
      sum(a[2] for a in p.values()) / 100,
      sum(z[1].get("energy", 0) for z in snap[121]["programs"].values()) / 100)

# Compare other awake participants on the same mornings. Repeated people and dates.
controls = []
for day, _, _ in pairs:
    if day < 82:
        continue
    t = day - 1
    distances = [nearest(t, n, True) for n, a in snap[t]["people"].items()
                 if a[1] and n in snap[t + 1]["people"] and snap[t + 1]["people"][n][1]]
    controls.append(sum(x <= 2 for x in distances) / len(distances))
print("mean next-morning-awake proximity across in-window cases", sum(controls) / len(controls))
