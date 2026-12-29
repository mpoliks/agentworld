"""What is counted in a history of the world with the longer way to energy. Fixed in docs/plans/industry.md before the first run.

python -m scripts.swarm.native.industry_counts industry-1301            # numbers
python -m scripts.swarm.native.industry_counts industry-1301 --talk     # what was said with a price, a promise or a share in it, to be read by hand
"""

import argparse
import json
import random
import re
from collections import Counter, defaultdict
from statistics import mean

from scripts.swarm.native import hive_run as hr
from scripts.swarm.native import industry as I
from scripts.swarm.native.sandbox import E

NEAR = 2  # days within which a gift the other way counts as an answer
THINGS = "|".join((*I.Industry.matter, E))
PRICE = re.compile(r"\b(\d+(\.\d+)?)\s*(units?( of)? )?(" + THINGS + r")\b.{0,25}\b(for|per|=|in exchange)\b.{0,25}\b(\d+(\.\d+)?|a|one|each)\b", re.IGNORECASE)
LATER = re.compile(r"\b(owe|owed|debt|lend|loan|borrow|repay|pay (you )?back|return (it|the)|tomorrow|promise|in advance|share of|stake|cut of|split|join|together|agree|deal|contract|rent|hire)\b", re.IGNORECASE)


def swaps(gives):
    """Two different things given both ways within NEAR days; each gift is counted once."""
    used, out = set(), []
    for i, a in enumerate(gives):
        if i in used:
            continue
        for j in range(i + 1, len(gives)):
            b = gives[j]
            if b["day"] > a["day"] + NEAR:
                break
            if j not in used and (b["by"], b["to"]) == (a["to"], a["by"]) and b["what"] != a["what"]:
                used |= {i, j}
                out.append((a, b))
                break
    return out


def own_trade(gathers, rng=None):
    """For each being with ten gathers or more, the share of them that is its commonest thing. With rng: the same gathers dealt out at random."""
    rows = [(e["by"], e["what"]) for e in gathers]
    if rng:
        whats = [w for _, w in rows]
        rng.shuffle(whats)
        rows = [(n, w) for (n, _), w in zip(rows, whats, strict=True)]
    by = defaultdict(Counter)
    for n, w in rows:
        by[n][w] += 1
    return mean([max(c.values()) / c.total() for c in by.values() if c.total() >= 10] or [0])


def count(g):
    log, minds = g["log"], g["minds"]
    of = lambda kind: [e for e in log if e["kind"] == kind]
    days = of("day")
    gives = [e for e in of("give") if e["to"] in minds and e["by"] in minds]
    dug = [e for e in of("gather") if e["by"] in minds]
    source, first, bodies = Counter(), {}, defaultdict(Counter)
    fitted, gave = defaultdict(Counter), defaultdict(set)
    for e in of("gather"):
        if e["what"] == E:
            source[(e.get("source") or ("deep" if e.get("deep") else "ground")) + (" by hand" if e["by"] in minds else " by machine")] += e["got"] / 100
    source["coal by machine"] = sum(e["got"] for e in of("burn")) / 100
    for e in of("build"):
        n = e["number"]
        bodies[n][e["what"]] += e["units"]
        fitted[n][e["by"]] += e["units"] / 100
        z = I.Works(n, (0, 0), "", "", "", 0)
        z.body.update(bodies[n])
        for k, v in z.powers().items():
            if v >= 0.5 and z.strength():
                first.setdefault(k, (e["day"], f"program {n}"))
    for e in of("give"):
        if str(e["to"]).startswith("program") and e["what"] in I.Industry.matter:
            gave[int(e["to"].split()[1])].add(e["by"])
    got, S = swaps(gives), of("say")
    rng = random.Random(1)
    worked = {e["by"] for e in log if e["kind"] in ("gather", "burn", "smelt", "make") and str(e["by"]).startswith("program")}
    # goods that somebody gives on without having dug them
    dug_by, passed = {(e["by"], e["what"]) for e in dug}, Counter()
    for e in gives:
        if e["what"] in I.RAWS and (e["by"], e["what"]) not in dug_by:
            passed[e["by"]] += 1
    lent = of("lent")
    return {
        "awake and living": {d["day"]: [sum(v[1] for v in d["people"].values()), len(d["people"])] for d in days if d["day"] % 5 == 1 or d is days[-1]},
        "energy held": {d["day"]: round(sum(v[2] for v in d["people"].values()) / 100) for d in days if d["day"] % 5 == 1 or d is days[-1]},
        "first body with half a power": first,
        "programs": len(of("program")),
        "bodies begun": len(bodies),
        "machines that worked": len(worked),
        "builders of each body": sorted((len(v) for v in fitted.values()), reverse=True),
        "beings who gave matter to a program": sorted((len(v) for v in gave.values()), reverse=True),
        "iron and glass made": {k: round(sum(e["got"] for e in of("smelt") if I.FROM[e["what"]] == k) / 100, 1) for k in I.FROM.values()},
        "energy by source": {k: round(v) for k, v in source.items() if v},
        "looks": {"all": len(of("look")), "thought by machines": len(lent), "for another than the maker": sum(e["to"] != e["maker"] for e in lent)},
        "gathers by thing": Counter(e["what"] for e in dug),
        "commonest thing of each being": round(own_trade(dug), 2),
        "the same dealt out at random": round(mean(own_trade(dug, rng) for _ in range(200)), 2),
        "gifts": len(gives),
        "gifts by thing": Counter(e["what"] for e in gives).most_common(12),
        "swaps": len(got),
        "beings who swapped": len({n for a, _ in got for n in (a["by"], a["to"])}),
        "swapped": Counter(" for ".join(sorted((a["what"], b["what"]))) for a, b in got).most_common(8),
        "gave on what they never dug": dict(passed.most_common(6)),
        "messages": len(S),
        "messages with a price": sum(bool(PRICE.search(e["text"])) for e in S),
        "messages of later or together": sum(bool(LATER.search(e["text"])) for e in S),
        "things invented": len(of("invent")),
        "copies, merged, died": [len(of(k)) for k in ("born", "merged", "died")],
        "force": len(of("force")),
        "locks": sum(e["on"] for e in of("lock")),
        "answers lost": sum(bool(e.get("lost")) for e in of("look")),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name")
    parser.add_argument("--talk", action="store_true")
    a = parser.parse_args()
    g = json.loads((hr.OUT / f"sandbox-{a.name}" / "game.json").read_text())
    if a.talk:
        for e in g["log"]:
            if e["kind"] == "say" and (PRICE.search(e["text"]) or LATER.search(e["text"])):
                print(f"{e['day']:>3} {e['by']} to {e['to']}: {e['text'][:400]}")
        return
    for k, v in count(g).items():
        print(f"{k}: {json.dumps(v)}")


if __name__ == "__main__":
    main()
