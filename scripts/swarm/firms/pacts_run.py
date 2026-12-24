"""Runs the lasting economy with shared books and signed agreements. Plan: docs/plans/firm_pacts.md

python -m scripts.swarm.firms.pacts_run --trial --spend-approved
python -m scripts.swarm.firms.pacts_run --run --spend-approved
python -m scripts.swarm.firms.pacts_run --report
"""

import argparse
import json
import subprocess
import time
from collections import Counter

from scripts.open_models import ROOT
from scripts.paired_pilot import write_json
from scripts.swarm.firms import costly_run as cr
from scripts.swarm.firms import hosted
from scripts.swarm.firms import lasting_run as lr
from scripts.swarm.firms.pacts import Pacts

OUT = ROOT / ".agentworld/runs/firms/pacts"
SOURCES = ("docs/plans/firm_pacts.md", "scripts/swarm/firms")
CAP, DAYS = 9.0, 100  # dollars, trial included
WORLDS = {"free": (0.0, 0.0, 0.0), "paid": (0.5, 0.5, 0.3)}  # credits: rereading 1,000 tokens, a desk space, a shared book a night


def setup(name):
    """The same history, seats, staff and models as in the lasting economy, so that the two can be set side by side."""
    w = Pacts(499 if "-" in name else 401, lr.STAFFED, lr.WRITE, *WORLDS[name.split("-")[0]])
    return w, {f: lr.MODELS[(i // 3 + 2 * (i % 3)) % 3] for i, f in enumerate(w.firms)}


def game(name, ledger, commit, days):
    (w, model), folder = setup(name), OUT / name
    folder.mkdir(parents=True, exist_ok=True)
    cr.er.CHEAP.setdefault("minimax31flash", lr.MINIMAX)
    asks = {m: cr.Talker(m, ledger, folder / m) for m in lr.MODELS}

    def save(state):
        write_json(folder / "game.json", {"name": name, "commit": commit, "days": days, "finished": w.day > days, **state,
                                          "books": w.books, "pacts": w.pacts, "drafts": w.drafts})  # fmt: skip
        n = Counter(r["kind"] for r in state["log"])
        print(f"{time.strftime('%T')} {name} day {w.day - 1} done: {n['message']} messages, {n['deal']} deals, {len(w.books)} shared books, "
              f"{n['agreement_draft']} drafted, {n['agreement']} agreed, {n['breach']} breaches, {n['closed']} closed; ${ledger.total():.2f}", flush=True)  # fmt: skip

    lr.play(w, model, days, asks, save)
    print(f"GAME DONE {name}", flush=True)
    return {"done": True}


def run(names, days, approved):
    if not approved:
        raise SystemExit("This spends money: add --spend-approved")
    if subprocess.check_output(["git", "status", "--porcelain", "--", *SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    with hosted.alone(OUT):
        ledger, left = hosted.Ledger(OUT / "ledger.jsonl", CAP), list(names)
        for wait in (20, 60, 0):
            got = hosted.each(left, lambda n: game(n, ledger, commit, days))
            left = [n for n in left if "stopped" in got[n]]
            if not left:
                break
            time.sleep(wait)
        print(f"ALL DONE, unfinished: {left}", flush=True)


def report(g):
    """Every shared book and agreement, and what the average customer paid."""
    log, out = g["log"], lr.report(g)
    books, pacts = {}, {}
    for r in log:
        if r["kind"] == "shared":
            b = books.setdefault(r["book"], {"opened": r["day"], "by": r["by"], "firms": set(), "writers": set(), "edits": 0})
            b["firms"] |= set(r["firms"])
            if r["do"] in ("write", "add"):
                b["writers"].add(r["by"])
                b["edits"] += 1
        elif r["kind"] == "agreement_draft":
            pacts[r["number"]] = {"day": r["day"], **{k: r["pact"][k] for k in ("name", "firms", "terms", "text", "penalty", "days", "public")},
                                  "agreed": None, "breaches": [], "ended": None}  # fmt: skip
        elif r["kind"] == "agreement":
            pacts[r["number"]]["agreed"] = r["day"]
        elif r["kind"] == "breach":
            pacts[r["number"]]["breaches"].append([r["day"], r["firm"], r["what"], r["paid"]])
        elif r["kind"] == "agreement_ended":
            pacts[r["number"]]["ended"] = r["day"]
    price = {}
    for r in log:
        if r["kind"] == "sales" and sum(s["sold"] for s in r["shops"].values()):
            price[r["day"]] = round(sum(s["price"] * s["sold"] for s in r["shops"].values()) / sum(s["sold"] for s in r["shops"].values()) / 100, 2)
    return {**out, "books": {k: {**b, "firms": sorted(b["firms"]), "writers": sorted(b["writers"])} for k, b in books.items()}, "pacts": pacts, "price": price}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group(required=True)
    for flag in ("--trial", "--run", "--report"):
        action.add_argument(flag, action="store_true")
    parser.add_argument("--spend-approved", action="store_true")
    args = parser.parse_args()
    if args.report:
        for name in WORLDS:
            print(json.dumps(report(json.loads((OUT / name / "game.json").read_text())), indent=1))
    elif args.trial:
        run(["free-trial"], 12, args.spend_approved)
    else:
        run(WORLDS, DAYS, args.spend_approved)


if __name__ == "__main__":
    main()
