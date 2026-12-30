"""Recount published outcomes only. No engine, prompts or model execution."""
import json
import subprocess
from collections import Counter, defaultdict
from fractions import Fraction
from statistics import mean

rev = "1e93d8e6792e79abb6d4649ac201a9fcbff4b632"
data = json.loads(subprocess.check_output(["git", "show", rev + ":outputs/native/gauge.json"]))
pairs = defaultdict(dict)
for r in data["answers"]:
    pair = pairs[r["name"], r["day"], r["round"]]
    assert r["arm"] in {"without", "with"} and r["arm"] not in pair
    pair[r["arm"]] = r
print("answers, unread", len(data["answers"]), sum(not r["read"] for r in data["answers"]))
print("round, arms", Counter((k[2], len(v)) for k, v in pairs.items()))


def count(first=False, fill=None):
    mornings = defaultdict(list)
    for (name, day, rnd), arms in pairs.items():
        if (first and rnd != 1) or (len(arms) < 2 and fill is None):
            continue
        assert len({(a["held"], a["need"], a["model"]) for a in arms.values()}) == 1
        scores = {k: int(a["took"] + a["dug"] > 0) for k, a in arms.items()}
        mornings[name, day].append((scores.get("without", int(fill == 0)), scores.get("with", fill)))
    totals = Counter()
    rates = []
    for (name, _), vals in mornings.items():
        off, on = [Fraction(sum(v), len(v)) for v in zip(*vals, strict=True)]
        rates.append((off, on))
        totals[name] += on - off
    # Exact null distribution, flipping all days of each participant together.
    ways = Counter({Fraction(0): 1})
    for delta in totals.values():
        new = Counter()
        for value, n in ways.items():
            new[value + delta] += n
            new[value - delta] += n
        ways = new
    observed = abs(sum(totals.values()))
    p = sum(n for v, n in ways.items() if abs(v) >= observed) / ways.total()
    print(len(mornings), len(totals), [float(mean(v)) for v in zip(*rates, strict=True)],
          float(sum(totals.values()) / len(mornings)), p)


count()
count(first=True)
count(fill=0)
count(fill=1)
print("unread in complete pairs", sum(not x["read"] for v in pairs.values() if len(v) == 2 for x in v.values()))
