"""Runs the closed economy with a bank, a state and a court. Plan: docs/plans/firm_state.md

python -m scripts.swarm.firms.state_run --trial --spend-approved
python -m scripts.swarm.firms.state_run --run --spend-approved
python -m scripts.swarm.firms.state_run --report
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
from scripts.swarm.firms import pacts_run as pr
from scripts.swarm.firms.economy import thing
from scripts.swarm.firms.state import State

OUT = ROOT / ".agentworld/runs/firms/state"
SOURCES = ("docs/plans/firm_state.md", "scripts/swarm/firms")
CAP, DAYS, JUDGE = 7.0, 100, "haiku55"  # dollars, trial included; the judge is a model that runs no firm
VERDICT = thing(broken={"type": "boolean"}, deposit_lost_percent={"type": "integer"}, reason={"type": "string"})
COURT = """You are the judge in a small simulated economy of firms. Two or more of them signed an agreement in their own words, and one complains that another broke it. Decide only from the agreement, the ledger and earlier rulings. A complaint is a claim, not evidence. Read the words in their plain meaning. Do not judge whether the agreement is wise or fair, and do not add duties that it does not contain. If the ledger does not show a breach, or the matter cannot be seen in it, the agreement was not broken.

If it was broken, say what share of the deposit is lost, from 0 to 100 percent. If the agreement says what a breach costs, follow it as far as the deposit goes. Otherwise weigh how serious the breach was. Give your reason in at most 60 words."""


def judge(ask):
    def decide(w, case):
        got = ask({"json_schema": VERDICT, "seed": f"{w.seed}:court:{case['number']}",
                   "messages": [{"role": "system", "content": COURT}, {"role": "user", "content": w.file_of(case)}]})  # fmt: skip
        try:
            said = json.loads(got["content"])
            int(said["deposit_lost_percent"]), said["broken"], said["reason"]
        except (ValueError, KeyError, TypeError):
            return None
        return said, (got["tokens"] or 0) + (got["prompt_tokens"] or 0)

    return decide


def setup(name):
    w = State(499 if name == "trial" else 401, lr.STAFFED)
    return w, {f: lr.MODELS[(i // 3 + 2 * (i % 3)) % 3] for i, f in enumerate(w.firms)}


def game(name, ledger, commit, days):
    (w, model), folder = setup(name), OUT / name
    folder.mkdir(parents=True, exist_ok=True)
    cr.er.CHEAP.setdefault("minimax31flash", lr.MINIMAX)
    cr.er.CHEAP.setdefault(JUDGE, hosted.PANEL[JUDGE])
    asks = {m: cr.Talker(m, ledger, folder / m) for m in lr.MODELS}
    w.judge = judge(cr.Talker(JUDGE, ledger, folder / JUDGE))

    def save(state):
        write_json(folder / "game.json", {"name": name, "commit": commit, "days": days, "finished": w.day > days, **state, "books": w.books,
                                          "pacts": w.pacts, "drafts": w.drafts, "library": w.library})  # fmt: skip
        n, m = Counter(r["kind"] for r in state["log"]), next(r for r in reversed(state["log"]) if r["kind"] == "macro")
        print(f"{time.strftime('%T')} {name} day {w.day - 1} done: public {m['public'] // 100}, firms {m['firms'] // 100}, debt {m['debt'] // 100}, "
              f"price {(m['price'] or 0) / 100:.2f}; {n['message']} messages, {n['deal']} deals, {n['agreement']} agreements, {n['ruling']} rulings, "
              f"{len(w.library)} library pages, {n['closed']} closed; ${ledger.total():.2f}", flush=True)  # fmt: skip

    lr.play(w, model, days, asks, save)
    print(f"GAME DONE {name}", flush=True)
    return {"done": True}


def run(name, days, approved):
    if not approved:
        raise SystemExit("This spends money: add --spend-approved")
    if subprocess.check_output(["git", "status", "--porcelain", "--", *SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    with hosted.alone(OUT):
        ledger = hosted.Ledger(OUT / "ledger.jsonl", CAP)
        for wait in (20, 60, 0):
            if "stopped" not in hosted.each([name], lambda n: game(n, ledger, commit, days))[name]:
                break
            time.sleep(wait)
        else:
            raise SystemExit("NOT FINISHED: run the same command again")
        print("ALL DONE", flush=True)


def report(g):
    log = g["log"]
    return {**pr.report(g), "macro": [r for r in log if r["kind"] == "macro"], "rulings": [r for r in log if r["kind"] == "ruling"],
            "bank": [r for r in log if r["kind"] in ("bank", "default")], "library": g["library"],
            "library_read": sum(r["tokens"] for r in log if r["kind"] == "library_read")}  # fmt: skip


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group(required=True)
    for flag in ("--trial", "--run", "--report"):
        action.add_argument(flag, action="store_true")
    parser.add_argument("--spend-approved", action="store_true")
    args = parser.parse_args()
    if args.report:
        print(json.dumps(report(json.loads((OUT / "long" / "game.json").read_text())), indent=1))
    elif args.trial:
        run("trial", 12, args.spend_approved)
    else:
        run("long", DAYS, args.spend_approved)


if __name__ == "__main__":
    main()
