"""Count only public physical events and record metadata. No engine execution."""
import json
import subprocess
from collections import Counter
from statistics import median


def history(rev):
    return json.loads(subprocess.check_output(["git", "show", rev + ":outputs/native/whole/written-1401.json"]))["log"]


rows = history("af075156096280e989f5fbff4704957a2a67ffc3")
old = history("c7df3fa")
assert rows[:len(old)] == old
days = {r["day"]: r for r in rows if r["kind"] == "day"}
assert rows[-1] == days[178]
people = set(days[121]["people"])
for d in (121, 161, 177, 178):
    p = days[d]["people"]
    e = [v[2] for v in p.values()]
    print(d, len(p), sum(v[1] for v in p.values()), median(e)/100, max(e)/100, max(e)/sum(e))
for start, stop in ((121, 160), (161, 177), (121, 176), (121, 177)):
    w = [r for r in rows if start <= r["day"] <= stop]
    gifts = [r for r in w if r["kind"] == "give" and r["by"] in people and r["to"] in people and r["by"] != r["to"]]
    degree = Counter(r[k] for r in gifts for k in ("by", "to"))
    c = Counter()
    for r in w:
        k = r["kind"]
        if k == "gather" and r["what"] != "energy" and r["by"] in people:
            c["dug"] += r["got"]
        if k == "build":
            c["built"] += r["units"]
        if k == "smelt" and r["what"] == "ore":
            c["iron"] += r["got"]
        if k == "burn" or (k == "gather" and r["what"] == "energy"):
            c["hand" if r["by"] in people else "machine"] += r["got"]
    print(start, stop, "gifts, energy, top involvement", len(gifts), sum(r["what"] == "energy" for r in gifts), max(degree.values()))
    print({k: v/100 for k, v in c.items()}, c["machine"]/(c["machine"]+c["hand"]))
    lookups = [r for r in w if r["kind"] == "looked up"]
    print("looks, searches, own", sum(r["kind"] == "look" for r in w), len(lookups), sum(r["by"] == r["whose"] for r in lookups))
    for k in ("private", "public"):
        sizes = [len(r[k]) for r in w if r["kind"] == "book" and r.get(k)]
        print(k, len(sizes), median(sizes))
