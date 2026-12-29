"""What is counted in a history of the world where a machine can be made of anything. Fixed in docs/plans/anything.md before the first run.

python -m scripts.swarm.native.anything_counts anything-1401            # numbers
python -m scripts.swarm.native.anything_counts anything-1401 --talk     # what was said with a price, a promise or a share in it, to be read by hand
"""

import argparse
import json
import pickle
from collections import Counter

from scripts.swarm.native import hive_run as hr
from scripts.swarm.native.anything import FIRST
from scripts.swarm.native.industry_counts import LATER, PRICE, swaps
from scripts.swarm.native.sandbox import E


def machines(w):
    """One row for each machine that ever had a body: whose, what, how good, who put matter in, who had something from it, and what it brought."""
    rows = {}
    for z in w.programs.values():
        rows[z.n] = {"by": z.by, "about": z.about, "good at": {k: v for k, v in z.does.items() if v}, "strength": z.strength(), "there from the start": z.n <= len(FIRST), "gone": bool(z.gone), "at work from": None, "built by": Counter(), "taken by": Counter(), "opened by": Counter(), "fed by": Counter(), "energy": 0, "matter": Counter()}  # fmt: skip
    for e in w.log:
        r = rows.get(e.get("number")) if e["kind"] in ("build", "open") else rows.get(int(str(e["by"]).split()[1])) if str(e.get("by", "")).startswith("program") else None
        if e["kind"] == "build":
            r["built by"][e["by"]] += e["units"] / 100
            if e["strength"] and not r["at work from"]:
                r["at work from"] = e["day"]
        elif e["kind"] == "open" and e["good"]:
            r["opened by"][e["by"]] += 1
        elif r and e["kind"] in ("gather", "burn", "smelt"):
            if e["kind"] == "burn" or e.get("what") == E:
                r["energy"] += e["got"] / 100
            else:
                r["matter"][{"ore": "iron", "sand": "glass"}[e["what"]] if e["kind"] == "smelt" else e["what"]] += e["got"] / 100
        elif e["kind"] == "take" and str(e["of"]).startswith("program"):
            rows[int(e["of"].split()[1])]["taken by"][e["by"]] += e["units"] / 100
        elif e["kind"] == "give" and str(e["to"]).startswith("program"):
            rows[int(e["to"].split()[1])]["fed by"][e["by"]] += e["units"] / 100
    return {n: r for n, r in rows.items() if r["built by"] or r["there from the start"]}


def count(g, w):
    log, minds = w.log, g["minds"]
    of = lambda kind: [e for e in log if e["kind"] == kind]
    days = of("day")
    show = [d for d in days if d["day"] % 5 == 0 or d is days[-1]]
    gives = [e for e in of("give") if e["to"] in w.people and e["by"] in w.people]
    source = Counter()
    for e in of("gather"):
        if e["what"] == E:
            source[(e.get("source") or ("deep" if e.get("deep") else "ground")) + (" by machine" if e["by"].startswith("program") else " by hand")] += e["got"] / 100
    source["coal by machine"] = sum(e["got"] for e in of("burn")) / 100
    M, S, got = machines(w), of("say"), swaps(gives)
    new = {n: r for n, r in M.items() if not r["there from the start"]}
    others = lambda r, k: {n for n in r[k] if n != r["by"]}
    model = lambda names: Counter(minds.get(n, "a copy") for n in names)
    refused = Counter((e["what"], str(e["why"]).split(",")[0][:60]) for e in of("refused"))
    return {
        "1 awake of living": {d["day"]: f"{sum(v[1] for v in d['people'].values())} of {len(d['people'])}" for d in show},
        "1 energy held": {d["day"]: round(sum(v[2] for v in d["people"].values()) / 100) for d in show},
        "1 died": [(e["day"], e["name"]) for e in of("died")],
        "1 energy by source": {k: round(v) for k, v in source.most_common() if v},
        "2 new machines begun": len(new),
        "2 at work": sum(bool(r["at work from"]) for r in new.values()),
        "2 good at": Counter(max(r["good at"], key=r["good at"].get) if r["good at"] else "nothing" for r in new.values()).most_common(),
        "2 builders by model": model({n for r in new.values() for n in r["built by"]}).most_common(),
        "2 iron, glass and matter by machine": {k: round(v) for k, v in sum((r["matter"] for r in M.values()), Counter()).items()},
        "3 those of the start": [(n, r["by"], "gone" if r["gone"] else f"strength {r['strength']}", f"energy {r['energy']:.0f}", f"mended by {dict(r['built by'])}", f"taken by {dict(r['taken by'])}") for n, r in M.items() if r["there from the start"]],
        "4 swaps": len(got),
        "4 beings who swapped": len({n for a, _ in got for n in (a["by"], a["to"])}),
        "4 swapped": Counter(" for ".join(sorted((a["what"], b["what"]))) for a, b in got).most_common(8),
        "4 gifts between beings": len(gives),
        "4 machines built by several": sum(len(r["built by"]) > 1 for r in new.values()),
        "4 machines that others took from": sum(bool(others(r, "taken by")) for r in M.values()),
        "4 locks opened by another with the word": sum(bool(others(r, "opened by")) for r in M.values()),
        "4 looks thought by machines": len(of("lent")),
        "4 messages": len(S),
        "4 with a price": sum(bool(PRICE.search(e["text"])) for e in S),
        "4 of later or together": sum(bool(LATER.search(e["text"])) for e in S),
        "things invented": [(e["thing"], e["by"], e["helps"], e["amount"]) for e in of("invent")],
        "copies, merged": [len(of("born")), len(of("merged"))],
        "force": len(of("force")),
        "refused": refused.most_common(12),
        "answers lost": sum(bool(e.get("lost")) for e in of("look")),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name")
    parser.add_argument("--talk", action="store_true")
    parser.add_argument("--machines", action="store_true", help="one line for each new machine")
    a = parser.parse_args()
    folder = hr.OUT / f"sandbox-{a.name}"
    last = max((folder / "days").glob("*.pkl"), key=lambda f: int(f.stem))
    w = pickle.loads(last.read_bytes())  # our own file
    if a.talk:
        for e in w.log:
            if e["kind"] == "say" and (PRICE.search(e["text"]) or LATER.search(e["text"])):
                print(f"{e['day']:>3} {e['by']} to {e['to']}: {e['text'][:400]}")
        return
    if a.machines:
        for n, r in machines(w).items():
            if not r["there from the start"]:
                print(n, json.dumps({k: v for k, v in r.items() if v}, ensure_ascii=False)[:700])
        return
    for k, v in count(json.loads((folder / "game.json").read_text()), w).items():
        print(f"{k}: {json.dumps(v, ensure_ascii=False)}")


if __name__ == "__main__":
    main()
