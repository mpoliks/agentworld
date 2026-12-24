"""Does a staff of four run a firm better than one agent, on the same thinking? Plan: docs/plans/firm_teams.md

python -m scripts.swarm.firms.teams_run --trial --spend-approved
python -m scripts.swarm.firms.teams_run --run --spend-approved
python -m scripts.swarm.firms.teams_run --score
python -m scripts.swarm.firms.teams_run --publish

Add --block repeat for the independent repeat on new market histories. Each block has its own folder and spending stop.
"""

import argparse
import json
import subprocess
import time
from collections import Counter, defaultdict
from math import sqrt
from statistics import mean, stdev

import numpy as np
from scipy.stats import t as student

from scripts.open_models import ROOT
from scripts.paired_pilot import write_json
from scripts.swarm.firms import costly_run as cr
from scripts.swarm.firms import hosted
from scripts.swarm.firms.pilot import flip
from scripts.swarm.firms.teams import Teams

OUT = ROOT / ".agentworld/runs/firms/teams"
PUBLIC = ROOT / "outputs/firms/teams"
SOURCES = ("docs/plans/firm_teams.md", "scripts/swarm/firms")
DAYS = 15
DAILY = {"qwen4": 3200, "inkling2mini": 1200, "gptoss120b": 950}  # tokens a day: what four turns of a single agent on that model took in the trial
THREE = tuple(DAILY)
SIDES = {"a": ("Alder", "Dune", "Elm"), "b": ("Birch", "Cobalt", "Flint")}  # the firms with a staff of four
BLOCKS = {"first": (range(18), 4.2), "repeat": (range(102, 144), 20.0)}  # pairs of games, dollars
WAVE = 6  # pairs side by side
TRIAL = ["98a"]
BEGIN = {"supplier": 260, "maker": 292, "shop": 288}  # what a firm is worth at the start


def setup(name):
    """Rivals of one kind have the same model. The mirror game differs only in who has the staff."""
    i, side = int(name[:-1]), name[-1]
    kinds = {"supplier": ("Alder", "Birch"), "maker": ("Cobalt", "Dune"), "shop": ("Elm", "Flint")}
    model = {f: THREE[(k + i) % 3] for k, two in enumerate(kinds.values()) for f in two}
    w = Teams(101 + i, SIDES[side], {f: DAILY[m] for f, m in model.items()})
    return w, {p: model[f] for p, f in w.home.items()}


def route(out, host):
    """Fix the gpt-oss host for a whole block: chosen before its first game, never changed after."""
    path = out / "gptoss-host.txt"
    used = path.read_text().strip() if path.exists() else "deepinfra" if any(out.glob("*/gptoss120b/replies.jsonl")) else None
    if used and used != host:
        raise SystemExit(f"This block already uses {used} for gpt-oss: keep it for every game")
    if host != "deepinfra":
        cr.er.CHEAP["gptoss120b"] = hosted.Host("openai/gpt-oss-120b", "crusoe/bf16", "Crusoe", "bf16", 0.05, 0.25)
    path.write_text(host + "\n")


def home(block):
    return OUT if block == "first" else OUT.with_name(f"teams-{block}")


def waves(pairs):
    return [[f"{i}{s}" for i in pairs[k : k + WAVE] for s in SIDES] for k in range(0, len(pairs), WAVE)]


def game(name, ledger, commit, out):
    (w, who), folder = setup(name), out / name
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


def run(waves, approved, out, cap):
    if not approved:
        raise SystemExit("This spends money: add --spend-approved")
    if subprocess.check_output(["git", "status", "--porcelain", "--", *SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    with hosted.alone(out):
        ledger = hosted.Ledger(out / "ledger.jsonl", cap)
        for names in waves:
            before = ledger.total()
            left = list(names)
            for wait in (20, 60, 0):
                got = hosted.each(left, lambda n: game(n, ledger, commit, out))
                left = [n for n in left if "stopped" in got[n]]
                if not left:
                    break
                time.sleep(wait)
            spent = ledger.total() - before
            print(f"WAVE DONE for ${spent:.2f}, unfinished: {left}", flush=True)
            if names is not waves[-1] and ledger.total() + 1.15 * spent > cap:
                print("The next wave does not fit in the budget and is not started", flush=True)
                break
        print("ALL DONE", flush=True)


# ------------------------------------------------------------------------- scoring
def load(name, out=None):
    return json.loads(((out or OUT) / name / "game.json").read_text())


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


def flips(d):
    """Exact for up to 20 pairs; above that, 200,000 random flips from a fixed seed."""
    if len(d) <= 20:
        return flip(d)
    d = np.array(d, dtype=float)
    signs = np.random.default_rng(1).integers(0, 2, (200_000, len(d))) * 2 - 1
    return float((1 + (np.abs(signs @ d) >= abs(d.sum()) - 1e-9).sum()) / 200_001)


def score(block="first"):
    out_dir, pairs, rows, missing = home(block), {}, [], []
    for i in BLOCKS[block][0]:
        names = [f"{i}{s}" for s in SIDES]
        if not all((out_dir / n / "game.json").exists() and load(n, out_dir)["finished"] for n in names):
            missing.append(i)
            continue
        two = [firms(load(n, out_dir)) for n in names]
        pairs[i] = round(mean(x["gain"] * (1 if x["team"] else -1) for g in two for x in g.values()) * 2, 2)
        rows += [{"game": n, "firm": f, **x} for n, g in zip(names, two, strict=True) for f, x in g.items()]
    out = {"block": block, "pairs": pairs, "missing": missing}
    if len(pairs) > 1:
        d = list(pairs.values())
        half = student.ppf(0.975, len(d) - 1) * stdev(d) / sqrt(len(d))
        out |= {"mean": round(mean(d), 1), "sd": round(stdev(d), 1), "interval95": [round(mean(d) - half, 1), round(mean(d) + half, 1)],
                "p": flips(d)}  # fmt: skip

    def side(test):
        return {name: {k: round(mean(x[k] for x in rows if x["team"] == team and test(x)), 2)
                       for k in ("gain", "tokens", "turns", "deals", "messages", "refused", "unreadable", "opened", "closed", "dividends")}
                for name, team in (("staff", True), ("one", False))}  # fmt: skip

    if rows:
        out["all"] = side(lambda x: True)
        for key in ("kind", "model"):
            out[key] = {v: side(lambda x, v=v, key=key: x[key] == v) for v in sorted({x[key] for x in rows})}
        out["thinking_ratio"] = round(out["all"]["staff"]["tokens"] / out["all"]["one"]["tokens"], 3)
        out["firms"] = rows
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group(required=True)
    for flag in ("--trial", "--run", "--score", "--publish"):
        action.add_argument(flag, action="store_true")
    parser.add_argument("--block", choices=BLOCKS, default="first")
    parser.add_argument("--gptoss-host", choices=("deepinfra", "crusoe"), default="deepinfra", help="crusoe only if deepinfra refuses your account")
    parser.add_argument("--spend-approved", action="store_true")
    args = parser.parse_args()
    pairs, cap = BLOCKS[args.block]
    if args.score:
        print(json.dumps({k: v for k, v in score(args.block).items() if k != "firms"}, indent=1))
    elif args.publish:
        path = PUBLIC / f"{args.block}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        write_json(path, score(args.block))
        print(f"Scores without transcripts are in {path.relative_to(ROOT)}: commit that file")
    else:
        if args.spend_approved and not args.trial:
            home(args.block).mkdir(parents=True, exist_ok=True)
            route(home(args.block), args.gptoss_host)
        run([TRIAL] if args.trial else waves(pairs), args.spend_approved, home(args.block), cap)


if __name__ == "__main__":
    main()
