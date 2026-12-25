"""Measures the two swarm games as docs/plans/native_hive.md asks.

python -m scripts.swarm.native.hive_report
"""

import json
from collections import Counter, defaultdict

from scripts.swarm.native.hive_run import GAMES, OUT


def report(g):
    log, by = g["log"], defaultdict(list)
    for r in log:
        by[r["kind"]].append(r)
    swarm = {n: v[1] for r in by["day"] for n, v in r["people"].items()}
    awake = Counter()
    for r in by["day"]:
        for _, s, up in r["people"].values():
            awake[s] += up
    days = len(by["day"])
    out = [f"{g['name']}: {days} days, member-days awake {sum(awake.values())} {dict(awake)}"]
    for d in (5, 10, 15, 20, 25, 30):
        if d <= days:
            c = Counter(s for _, s, up in by["day"][d - 1]["people"].values() if up)
            out.append(f"  day {d}: awake {dict(c)}")
    sites, work, crowd = defaultdict(set), defaultdict(Counter), Counter()
    for r in by["shift"]:
        s = swarm.get(r["by"])
        sites[s, r["day"]].add(r["site"])
        work[s]["gather " + r["what"]] += 1
    for r in by["composed"]:
        work[swarm.get(r["by"])]["join"] += 1
        work[swarm.get(r["by"])]["units joined"] += r["units"] // 100
    for s in sorted(set(swarm.values())):
        n = [len(sites[s, d]) for d in range(1, days + 1)]
        out.append(f"  {s}: different sites a day {n}; {dict(work[s])}")
    for r in by["day"]:
        crowd[r["day"]] = max(Counter((tuple(v[0]), v[1]) for v in r["people"].values() if v[2]).values(), default=0)
    out.append(f"  most members of one swarm on one tile, by day {list(crowd.values())}")
    out.append(f"  shifts {len(by['shift'])}, refused {Counter(r['what'] for r in by['refused']).most_common(6)}")
    out.append(f"  counts { {k: len(v) for k, v in by.items() if k not in ('day', 'shift', 'turn', 'tokens')} }")
    out.append(f"  tokens written {sum(r['tokens'] for r in by['tokens'])} in {len(by['tokens'])} calls")
    out.append("  things " + "; ".join(f"{t}={'+'.join(k['parts'])} ({k['nature']} {k['strength']})" for t, k in g["types"].items() if k["parts"]))
    return "\n".join(out)


if __name__ == "__main__":
    for name in GAMES:
        print(report(json.loads((OUT / name / "game.json").read_text())))
        rows = [json.loads(x)["reply"] for x in (OUT / name / "inkling2mini" / "replies.jsonl").open()]
        print(f"  cost ${sum(r['cost'] or 0 for r in rows):.2f}")
