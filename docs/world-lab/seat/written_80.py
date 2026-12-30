"""Public continuation only. No imports from the engine."""
import json
import subprocess
from collections import Counter


def events(rev):
    path = rev + ":outputs/native/whole/written-1401.json"
    return json.loads(subprocess.check_output(["git", "show", path]))["log"]


original = events("8f91f5e")
rows = events("99174ec")
assert rows[:len(original)] == original
print("last morning", rows[-1]["day"])
for d in (80,81):
    snap, = [r for r in rows if r["kind"]=="day" and r["day"]==d]
    p,z = snap["people"],snap["programs"]
    print("morning, awake, living, participant energy, machine energy",d,
          sum(a[1] for a in p.values()),len(p),sum(a[2] for a in p.values())/100,
          sum(a[1].get("energy",0) for a in z.values())/100)

def machine(s):
    return s.startswith("program ")

for start in (31,61,71):
    c = Counter()
    for r in rows:
        if not start<=r["day"]<=(40 if start==31 else 80):
            continue
        k = r["kind"]
        if k=="burn" or (k=="gather" and r["what"]=="energy"):
            c["machine" if machine(r["by"]) else "hand"]+=r["got"]
        elif k=="give" and r["what"]=="energy" and machine(r["to"]) and not machine(r["by"]):
            c["deposit"]+=r["units"]
        elif k=="take" and r["what"]=="energy" and machine(r["of"]) and not machine(r["by"]):
            c["withdrawal"]+=r["units"]
    print(start,{k:v/100 for k,v in c.items()},c["machine"]/(c["machine"]+c["hand"]))

later=[r for r in rows if 41<=r["day"]<=80]
reads=[r for r in later if r["kind"]=="read" and r["hands"]!=[r["by"]]]
print("other-author reads, readers, pieces, coauthor reads",len(reads),
      len({r["by"] for r in reads}),len({r["number"] for r in reads}),
      sum(r["by"] in r["hands"] for r in reads))
print("unread",sum(not r["read"] for r in later if r["kind"]=="look"))
