"""Why does a staff do worse than one agent? Plan: docs/plans/firm_crews.md

python -m scripts.swarm.firms.crews_run --trial --spend-approved
python -m scripts.swarm.firms.crews_run --run --spend-approved
python -m scripts.swarm.firms.crews_run --score      # only after the log says ALL DONE
python -m scripts.swarm.firms.crews_run --publish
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
from scripts.swarm.firms.crews import KINDS, Crews
from scripts.swarm.firms.economy import NAMES
from scripts.swarm.firms.teams_run import BEGIN, DAILY, DAYS, THREE, flips

OUT = ROOT / ".agentworld/runs/firms/crews"
PUBLIC = ROOT / "outputs/firms/crews/first.json"
SOURCES = ("docs/plans/firm_crews.md", "scripts/swarm/firms")
CAP = 8.5  # dollars, trial included
SETS = range(9)  # sets of four games
WAVE = 3  # sets side by side
TRIAL = ["98-0"]
MAIN = (("free", "fixed"), ("quiet", "fixed"))
OTHER = (("fixed", "one"), ("free", "one"), ("quiet", "one"))
LAYERS = len(KINDS)
KIND = {n: k for k in NAMES for n in NAMES[k][:LAYERS]}


def setup(name):
    """Four games make a set: same history and models, and each firm is run in each of the four ways once."""
    i, turn = map(int, name.split("-"))
    crew, model = {}, {}
    for k, kind in enumerate(NAMES):
        for j, f in enumerate(NAMES[kind][:LAYERS]):
            crew[f], model[f] = KINDS[(j + k + turn) % LAYERS], THREE[(k + i) % len(THREE)]
    w = Crews(301 + i, crew, {f: DAILY[m] for f, m in model.items()})
    return w, {p: model[f] for p, f in w.home.items()}


def waves():
    return [[f"{i}-{t}" for i in SETS[k : k + WAVE] for t in range(LAYERS)] for k in range(0, len(SETS), WAVE)]


def game(name, ledger, commit):
    (w, who), folder = setup(name), OUT / name
    talkers = {m: cr.Talker(m, ledger, folder / m) for m in THREE}

    def save(state):
        write_json(folder / "game.json", {"name": name, "commit": commit, "days": DAYS, "crew": w.crew, "daily": w.daily, "home": w.home, "seats": who,
                                          "left": w.left, "finished": w.day > DAYS or not w.people(), **state})  # fmt: skip
        n = Counter(r["kind"] for r in state["log"])
        print(f"{time.strftime('%T')} {name} day {w.day} {w.times[w.time]}: {n['message']} messages, {n['deal']} deals, {n['closed']} closed; "
              f"${ledger.total():.2f}", flush=True)  # fmt: skip

    cr.play(w, DAYS, {p: talkers[m] for p, m in who.items()}, save)
    print(f"GAME DONE {name}", flush=True)
    return {"done": True}


def run(groups, approved):
    if not approved:
        raise SystemExit("This spends money: add --spend-approved")
    if subprocess.check_output(["git", "status", "--porcelain", "--", *SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    with hosted.alone(OUT):
        ledger = hosted.Ledger(OUT / "ledger.jsonl", CAP)
        for names in groups:
            before, left = ledger.total(), list(names)
            for wait in (20, 60, 0):
                got = hosted.each(left, lambda n: game(n, ledger, commit))
                left = [n for n in left if "stopped" in got[n]]
                if not left:
                    break
                time.sleep(wait)
            spent = ledger.total() - before
            print(f"WAVE DONE for ${spent:.2f}, unfinished: {left}", flush=True)
            if names is not groups[-1] and ledger.total() + 1.15 * spent > CAP:
                print("The next wave does not fit in the budget and is not started", flush=True)
                break
        print("ALL DONE", flush=True)


# ------------------------------------------------------------------------- scoring
def load(name):
    return json.loads((OUT / name / "game.json").read_text())


def firms(g):
    """For each firm: what it gained, dividends included, and how it worked."""
    home, n, paid = g["home"], defaultdict(Counter), Counter()
    last = [r for r in g["log"] if r["kind"] == "books"][-1]["firms"]
    for t in g["turns"]:
        n[home[t["person"]]]["tokens"] += t["tokens"] or 0
        n[home[t["person"]]]["turns"] += 1
    answered = {r["number"] for r in g["log"] if r["kind"] in ("deal", "declined")}
    taken_back = {r["number"] for r in g["log"] if r["kind"] == "withdrawn"}
    for r in g["log"]:
        k = r["kind"]
        if k == "dividend":
            paid[r["firm"]] += r["amount"] / 100
        elif k == "deal":
            n[r["deal"]["from"]]["deals"] += 1
            n[r["deal"]["to"]]["deals"] += 1
        elif k == "message":
            f = home[r["from"]]
            n[f]["inside" if home.get(r["to"], r["to"]) == f else "outside"] += 1
        elif k == "offer":
            n[r["deal"]["from"]]["offers"] += 1
            if r["number"] not in taken_back:
                n[r["deal"]["to"]]["asked"] += 1
                n[r["deal"]["to"]]["unanswered"] += r["number"] not in answered
        elif k in ("refused", "unreadable"):
            n[home[r["by"]]][k] += 1
        elif k == "closed":
            n[r["firm"]]["closed"] += 1
        elif k == "made":
            n[r["firm"]]["made"] += r["units"]
    for p, tokens in g["left"].items():
        n[home[p]]["debt"] += max(0, -tokens)
    return {f: {"crew": g["crew"][f], "kind": KIND[f], "model": g["seats"][next(p for p, h in home.items() if h == f)],
                "gain": round((b["cash"] + 250 * b["parts"] + 400 * b["goods"]) / 100 - BEGIN[KIND[f]] + paid[f], 2),
                **{k: n[f][k] for k in COUNTS}} for f, b in last.items()}  # fmt: skip


COUNTS = ("tokens", "debt", "turns", "deals", "offers", "asked", "unanswered", "inside", "outside", "made", "refused", "unreadable", "closed")


def compare(sets, a, b):
    d = [s[a] - s[b] for s in sets.values()]
    half = student.ppf(0.975, len(d) - 1) * stdev(d) / sqrt(len(d))
    return {"mean": round(mean(d), 1), "sd": round(stdev(d), 1), "interval95": [round(mean(d) - half, 1), round(mean(d) + half, 1)], "p": flips(d),
            "sets_ahead": sum(x > 0 for x in d)}  # fmt: skip


def score():
    sets, rows, missing = {}, [], []
    for i in SETS:
        names = [f"{i}-{t}" for t in range(LAYERS)]
        if not all((OUT / n / "game.json").exists() and load(n)["finished"] for n in names):
            missing.append(i)
            continue
        here = [{"game": n, "firm": f, **x} for n in names for f, x in firms(load(n)).items()]
        sets[i] = {k: round(mean(x["gain"] for x in here if x["crew"] == k), 2) for k in KINDS}
        rows += here
    out = {"sets": sets, "missing": missing}
    if len(sets) > 1:
        out["main"] = {f"{a} - {b}": compare(sets, a, b) for a, b in MAIN}
        ranked, worst = sorted(out["main"].values(), key=lambda x: x["p"]), 0
        for k, x in enumerate(ranked):  # Holm
            worst = x["p_adjusted"] = min(1.0, max(worst, x["p"] * (len(ranked) - k)))
        out["other"] = {f"{a} - {b}": compare(sets, a, b) for a, b in OTHER}

    def average(rows):
        return {k: {c: round(mean(x[c] for x in rows if x["crew"] == k), 2) for c in ("gain", *COUNTS)} for k in KINDS}

    if rows:
        out["all"] = average(rows)
        for key in ("kind", "model"):
            out[key] = {v: average([x for x in rows if x[key] == v]) for v in sorted({x[key] for x in rows})}
        out["firms"] = rows
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group(required=True)
    for flag in ("--trial", "--run", "--score", "--publish"):
        action.add_argument(flag, action="store_true")
    parser.add_argument("--spend-approved", action="store_true")
    args = parser.parse_args()
    if args.score:
        print(json.dumps({k: v for k, v in score().items() if k != "firms"}, indent=1))
    elif args.publish:
        PUBLIC.parent.mkdir(parents=True, exist_ok=True)
        write_json(PUBLIC, score())
        print(f"Scores are in {PUBLIC.relative_to(ROOT)}: commit that file")
    else:
        run([TRIAL] if args.trial else waves(), args.spend_approved)


if __name__ == "__main__":
    main()
