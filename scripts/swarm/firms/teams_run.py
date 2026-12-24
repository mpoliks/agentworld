"""Does a staff of four run a firm better than one agent, on the same thinking? Plan: docs/plans/firm_teams.md

python -m scripts.swarm.firms.teams_run --trial --spend-approved
python -m scripts.swarm.firms.teams_run --run --spend-approved
python -m scripts.swarm.firms.teams_run --score
"""

import argparse
import json
import subprocess
import time
from collections import Counter, defaultdict
from math import sqrt
from statistics import mean, stdev

from scipy.stats import t as student

from scripts.open_models import ROOT
from scripts.paired_pilot import write_json
from scripts.swarm.firms import costly_run as cr
from scripts.swarm.firms import hosted
from scripts.swarm.firms.pilot import flip
from scripts.swarm.firms.teams import Teams

OUT = ROOT / ".agentworld/runs/firms/teams"
SOURCES = ("docs/plans/firm_teams.md", "scripts/swarm/firms")
CAP, DAYS = 4.2, 15
DAILY = {"qwen4": 3200, "inkling2mini": 1200, "gptoss120b": 950}  # tokens a day: what four turns of a single agent on that model took in the trial
THREE = tuple(DAILY)
SIDES = {"a": ("Alder", "Dune", "Elm"), "b": ("Birch", "Cobalt", "Flint")}  # the firms with a staff of four
PAIRS = range(12)
WAVES = [[f"{i}{s}" for i in w for s in SIDES] for w in (PAIRS[:6], PAIRS[6:])]
TRIAL = ["98a"]
BEGIN = {"supplier": 260, "maker": 292, "shop": 288}  # what a firm is worth at the start


def setup(name):
    """Rivals of one kind have the same model. The mirror game differs only in who has the staff."""
    i, side = int(name[:-1]), name[-1]
    kinds = {"supplier": ("Alder", "Birch"), "maker": ("Cobalt", "Dune"), "shop": ("Elm", "Flint")}
    model = {f: THREE[(k + i) % 3] for k, two in enumerate(kinds.values()) for f in two}
    w = Teams(101 + i, SIDES[side], {f: DAILY[m] for f, m in model.items()})
    return w, {p: model[f] for p, f in w.home.items()}


def game(name, ledger, commit):
    (w, who), folder = setup(name), OUT / name
    talkers = {m: cr.Talker(m, ledger, folder / m) for m in THREE}

    def save(state):
        write_json(folder / "game.json", {"name": name, "commit": commit, "layers": 2, "staffed": True, "days": DAYS, "teams": sorted(w.teams),
                                          "daily": w.daily, "home": w.home, "seats": who, "finished": w.day > DAYS or not w.people(), **state})  # fmt: skip
        n = Counter(r["kind"] for r in state["log"])
        print(f"{time.strftime('%T')} {name} day {w.day} {w.times[w.time]}: {n['message']} messages, {n['deal']} deals, {n['closed']} closed; "
              f"${ledger.total():.2f}", flush=True)  # fmt: skip

    cr.play(w, DAYS, {p: talkers[m] for p, m in who.items()}, save)
    print(f"GAME DONE {name}", flush=True)
    return {"done": True}


def run(waves, approved):
    if not approved:
        raise SystemExit("This spends money: add --spend-approved")
    if subprocess.check_output(["git", "status", "--porcelain", "--", *SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    with hosted.alone(OUT):
        ledger = hosted.Ledger(OUT / "ledger.jsonl", CAP)
        for names in waves:
            before = ledger.total()
            left = list(names)
            for wait in (20, 60, 0):
                got = hosted.each(left, lambda n: game(n, ledger, commit))
                left = [n for n in left if "stopped" in got[n]]
                if not left:
                    break
                time.sleep(wait)
            spent = ledger.total() - before
            print(f"WAVE DONE for ${spent:.2f}, unfinished: {left}", flush=True)
            if names is not waves[-1] and ledger.total() + 1.15 * spent > CAP:
                print("The next wave does not fit in the budget and is not started", flush=True)
                break
        print("ALL DONE", flush=True)


# ------------------------------------------------------------------------- scoring
def load(name):
    return json.loads((OUT / name / "game.json").read_text())


def firms(g):
    """For each firm: what it gained, dividends included, and how it was run."""
    kind = {f.name: f.kind for f in Teams(1, (), dict.fromkeys(("Alder", "Birch", "Cobalt", "Dune", "Elm", "Flint"), 1)).firms.values()}
    last = [r for r in g["log"] if r["kind"] == "books"][-1]["firms"]
    paid, used, turns, n = Counter(), Counter(), Counter(), defaultdict(Counter)
    for t in g["turns"]:
        used[g["home"][t["person"]]] += t["tokens"] or 0
        turns[g["home"][t["person"]]] += 1
    for r in g["log"]:
        if r["kind"] == "dividend":
            paid[r["firm"]] += r["amount"] / 100
        for f in {"deal": [r["deal"]["from"], r["deal"]["to"]]}.get(r["kind"], []) if r["kind"] == "deal" else []:
            n[f]["deals"] += 1
        if r["kind"] == "message":
            n[g["home"][r["from"]]]["messages"] += 1
        if r["kind"] in ("refused", "unreadable"):
            n[g["home"][r["by"]]][r["kind"]] += 1
        if r["kind"] == "line" and r["do"] == "open":
            n[r["firm"]]["opened"] += 1
        if r["kind"] == "closed":
            n[r["firm"]]["closed"] += 1
    return {f: {"team": f in g["teams"], "kind": kind[f], "model": g["seats"][f"{f} boss"],
                "gain": round((b["cash"] + 250 * b["parts"] + 400 * b["goods"]) / 100 - BEGIN[kind[f]] + paid[f], 2),
                "dividends": round(paid[f], 2), "tokens": used[f], "turns": turns[f],
                **{k: n[f][k] for k in ("deals", "messages", "refused", "unreadable", "opened", "closed")}} for f, b in last.items()}  # fmt: skip


def score():
    pairs, rows, missing = {}, [], []
    for i in PAIRS:
        names = [f"{i}{s}" for s in SIDES]
        if not all((OUT / n / "game.json").exists() and load(n)["finished"] for n in names):
            missing.append(i)
            continue
        two = [firms(load(n)) for n in names]
        pairs[i] = round(mean(x["gain"] * (1 if x["team"] else -1) for g in two for x in g.values()) * 2, 2)
        rows += [x for g in two for x in g.values()]
    out = {"pairs": pairs, "missing": missing}
    if len(pairs) > 1:
        d = list(pairs.values())
        half = student.ppf(0.975, len(d) - 1) * stdev(d) / sqrt(len(d))
        out |= {"mean": round(mean(d), 1), "sd": round(stdev(d), 1), "interval95": [round(mean(d) - half, 1), round(mean(d) + half, 1)],
                "p": flip(d)}  # fmt: skip

    def side(test):
        return {name: {k: round(mean(x[k] for x in rows if x["team"] == team and test(x)), 2)
                       for k in ("gain", "tokens", "turns", "deals", "messages", "refused", "unreadable", "opened", "closed", "dividends")}
                for name, team in (("staff", True), ("one", False))}  # fmt: skip

    if rows:
        out["all"] = side(lambda x: True)
        for key in ("kind", "model"):
            out[key] = {v: side(lambda x, v=v, key=key: x[key] == v) for v in sorted({x[key] for x in rows})}
        out["thinking_ratio"] = round(out["all"]["staff"]["tokens"] / out["all"]["one"]["tokens"], 3)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group(required=True)
    for flag in ("--trial", "--run", "--score"):
        action.add_argument(flag, action="store_true")
    parser.add_argument("--spend-approved", action="store_true")
    args = parser.parse_args()
    if args.score:
        print(json.dumps(score(), indent=1))
    else:
        run([TRIAL] if args.trial else WAVES, args.spend_approved)


if __name__ == "__main__":
    main()
