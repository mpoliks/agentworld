"""Read only published JSON, with no simulation or model imports."""
from collections import Counter
import json
import subprocess


def history(name):
    source = "8f91f5e:outputs/native/whole/" + name + "-1401.json"
    return json.loads(subprocess.check_output(["git", "show", source]))["log"]


for world in ("anything", "written"):
    rows = history(world)
    energy = Counter()
    for r in rows:
        if 31 <= r["day"] <= 40 and (r["kind"] == "burn" or
                (r["kind"] == "gather" and r["what"] == "energy")):
            energy[r["kind"], r["by"].startswith("program ")] += r["got"]
    hand = energy["gather", False]
    gathered = energy["gather", True] + hand
    gross = sum(energy.values())
    print(world, "all, machine share, gathering only, machine share",
          gross/100, 1-hand/gross, gathered/100, 1-hand/gathered)
    print("unread", sum(not r["read"] for r in rows if r["kind"]=="look"), "lost looks", sum(bool(r.get("lost")) for r in rows if r["kind"]=="look"))

for r in rows:
    if r["kind"] == "day" and r["day"] in (15, 16, 25, 26, 40, 41):
        print("morning, awake, living", r["day"], sum(p[1] for p in r["people"].values()), len(r["people"]))
w = [r for r in rows if r["kind"] == "wrote"]
print("entries, pieces, writers, attached pieces", len(w), len({r["number"] for r in w}),
      len({r["by"] for r in w}), len({r["number"] for r in w if r["on"]}))
reads = [r for r in rows if r["kind"] == "read" and r["hands"] != [r["by"]]]
print("other-author reads, distinct readers, pieces, coauthor reads", len(reads),
      len({r["by"] for r in reads}), len({r["number"] for r in reads}),
      sum(r["by"] in r["hands"] for r in reads))
for day in range(34, 41):
    events = [r for r in rows if r["day"] == day]
    direct = sum(r["units"] for r in events if r["kind"]=="give" and r["by"]=="Jost"
                 and r["to"]=="Bask" and r["what"]=="energy")
    taken = sum(r["units"] for r in events if r["kind"]=="take" and r["by"]=="Bask"
                and r["of"]=="program 29" and r["what"]=="energy")
    inputs = [(r["what"], r["units"]/100) for r in events if r["kind"]=="build"
              and r["number"]==29 and r["by"]=="Bask"]
    print(day, "direct, taken, inputs", direct/100, taken/100, inputs)
