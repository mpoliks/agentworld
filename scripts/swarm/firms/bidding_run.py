"""Runs the economy with a nightly auction of thinking. Exploratory. Plan: docs/plans/firm_bidding.md

python -m scripts.swarm.firms.bidding_run --run --spend-approved
python -m scripts.swarm.firms.bidding_run --report
"""

import argparse
import json
import subprocess
import time
from collections import Counter, defaultdict
from statistics import mean

from scripts.open_models import ROOT
from scripts.paired_pilot import write_json
from scripts.swarm.firms import costly_run as cr
from scripts.swarm.firms import hosted
from scripts.swarm.firms.bidding import Bidding
from scripts.swarm.firms.costly import Costly
from scripts.swarm.firms.economy import TIMES

OUT = ROOT / ".agentworld/runs/firms/bidding"
SOURCES = ("docs/plans/firm_bidding.md", "scripts/swarm/firms")
CAP, DAYS = 4.0, 25
SUPPLY = {"free": None, "ample": 40000, "scarce": 20000, "tight": 10000}  # new tokens a day for the whole economy
STUDY = {f"{arm}-{i}": (arm, False, i) for arm in SUPPLY for i in range(3)}
STUDY |= {f"staff-{i}": ("scarce", True, i) for i in range(3)}


def world(name):
    arm, staffed, i = STUDY[name]
    if SUPPLY[arm] is None:
        return Costly(i + 1, 2, staffed, pool=True, change=True)
    return Bidding(i + 1, 2, staffed, SUPPLY[arm])


def game(name, ledger, commit):
    w, folder = world(name), OUT / name
    arm, staffed, shift = STUDY[name]
    who = cr.seats(w, shift)
    talkers = {m: cr.Talker(m, ledger, folder / m) for m in cr.FIVE}

    def save(state):
        write_json(folder / "game.json", {"name": name, "arm": arm, "commit": commit, "layers": 2, "staffed": staffed, "days": DAYS,
                                          "supply": SUPPLY[arm], "home": w.home, "seats": who, **state})  # fmt: skip
        n = Counter(r["kind"] for r in state["log"])
        last = w.auctions[-1]["price"] / 100 if getattr(w, "auctions", None) else 0
        print(f"{time.strftime('%T')} {name} day {w.day} {TIMES[w.time]}: {n['message']} messages, {n['deal']} deals, {n['closed']} closed, "
              f"thinking at {last:.2f}; ${ledger.total():.2f}", flush=True)  # fmt: skip

    cr.play(w, DAYS, {p: talkers[m] for p, m in who.items()}, save)
    print(f"GAME DONE {name}", flush=True)
    return {"done": True}


def run(names, approved):
    if not approved:
        raise SystemExit("This spends money: add --spend-approved")
    if subprocess.check_output(["git", "status", "--porcelain", "--", *SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    with hosted.alone(OUT):
        ledger = hosted.Ledger(OUT / "ledger.jsonl", CAP)
        for wait in (20, 60, 0):
            got = hosted.each(names, lambda n: game(n, ledger, commit))
            names = [n for n in names if "stopped" in got[n]]
            if not names:
                break
            time.sleep(wait)
        print("ALL DONE, unfinished:", names, flush=True)


# ------------------------------------------------------------------------- reading
def load(name):
    return json.loads((OUT / name / "game.json").read_text())


def measures(g):
    m = cr.measures(g)
    nights = [r for r in g["log"] if r["kind"] == "auction"]
    bought, spent, resold = Counter(), Counter(), Counter()
    for r in nights:
        bought.update(r["got"])
        spent.update(r["paid"])
        resold.update(r["sold"])
        spent.subtract(r["earned"])
    used = Counter()
    for t in g["turns"]:
        used[g["home"][t["person"]]] += t["tokens"] or 0
    total = sum(used.values())
    return m | {
        "price": [r["price"] / 100 for r in nights], "bought": dict(bought), "resold": dict(resold),
        "thinking_paid": {f: n / 100 for f, n in spent.items()}, "used": dict(used),
        "biggest_share": round(max(used.values()) / total, 2) if total else 0,
        "unsold": sum(max(0, (g.get("supply") or 0) - sum(r["got"].values()) + sum(r["sold"].values())) for r in nights),
        "silent_nights": dict(Counter(r["firm"] for r in g["log"] if r["kind"] == "silent")),
    }  # fmt: skip


def report():
    games = {n: measures(load(n)) for n in STUDY if (OUT / n / "game.json").exists()}
    arms = defaultdict(lambda: defaultdict(list))
    for n, m in games.items():
        a = arms[n.rsplit("-", 1)[0]]
        for k in ("all_firms", "tokens_a_turn", "turns_taken", "messages", "deals", "sold", "unreadable", "cost", "biggest_share", "unsold"):
            a[k].append(m[k])
        for k, v in m["gain_by_layer"].items():
            a[k].append(v)
        a["tokens"].append(sum(m["used"].values()))
        a["price"].append(round(mean(m["price"]), 2) if m["price"] else 0)
        a["late_price"].append(round(mean(m["price"][-10:]), 2) if m["price"] else 0)
        a["thinking_paid"].append(round(sum(m["thinking_paid"].values()), 1))
        a["resold"].append(sum(m["resold"].values()))
        a["silent"].append(sum(m["silent_nights"].values()))
        a["closed"].append(len(m["closed"]))
        a["opened"].append(len(m["opened"]))
        a["shop_price"].append(m["shop_price"][1])
    return {"games": games, "arms": {a: {k: [round(mean(v), 2), v] for k, v in d.items()} for a, d in arms.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--run", nargs="*", choices=STUDY)
    action.add_argument("--report", action="store_true")
    parser.add_argument("--spend-approved", action="store_true")
    args = parser.parse_args()
    if args.report:
        print(json.dumps(report(), indent=1))
    else:
        run(args.run or list(STUDY), args.spend_approved)


if __name__ == "__main__":
    main()
