"""Runs the economy with paid thinking on cheap hosted models. Exploratory. Plan: docs/plans/firm_thinking.md

python -m scripts.swarm.firms.costly_run --run --spend-approved
python -m scripts.swarm.firms.costly_run --report
"""

import argparse
import json
import subprocess
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from statistics import mean

from scripts.open_models import ROOT
from scripts.paired_pilot import write_json
from scripts.swarm.firms import economy_run as er
from scripts.swarm.firms import hosted
from scripts.swarm.firms.costly import Costly
from scripts.swarm.firms.economy import TIMES
from scripts.swarm.firms.society import WHO

OUT = ROOT / ".agentworld/runs/firms/costly"
SOURCES = ("docs/plans/firm_thinking.md", "scripts/swarm/firms")
CAP, DAYS, LIMIT = 5.0, 15, 10000
FIVE = ("gemma4", "qwen4", "inkling2mini", "gptoss120b", "solarmini")
ARMS = {  # each adds one thing to the one before
    "before": {},
    "shared": {"pool": True},
    "change": {"pool": True, "change": True},
    "cheap": {"pool": True, "change": True, "rate": 0.25},
    "dear": {"pool": True, "change": True, "rate": 1.0},
}
STUDY = {f"{arm}-{i}": (arm, False, i) for arm in ARMS for i in range(3)}  # i: market history and shift of the models
STUDY |= {"staff-free": ("change", True, 0), "staff-cheap": ("cheap", True, 0), "staff-dear": ("dear", True, 0)}


class Talker(er.Nested):

    def __init__(self, name, ledger, folder, **more):
        super().__init__(name, ledger, folder, host=er.CHEAP[name], **more)

    def body(self, payload):
        return {**super().body(payload), "max_tokens": LIMIT}


def seats(world, shift):
    return {p: FIVE[(i + shift) % len(FIVE)] for i, p in enumerate(world.home)}


def play(w, days, asks, save=lambda _: None, workers=24):
    turns = []

    def ask(person, system, user, schema):
        got = asks[person]({"json_schema": schema, "seed": f"{w.seed}:{w.turn}:{person}",
                            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})  # fmt: skip
        try:
            return json.loads(got["content"]), got
        except ValueError:
            return None, got

    with ThreadPoolExecutor(workers) as pool:

        def everyone(job, who):
            return dict(zip(who, pool.map(job, who), strict=True))

        for p, (said, _) in everyone(lambda p: ask(p, w.rules(p), er.ASK_WHO, WHO), w.people()).items():
            if said:
                w.identity[p] = f"{str(said['name'])[:60]}. {str(said['identity'])[:800]}"
        for _ in range(days * len(w.times)):
            views = {p: w.view(p) for p in w.ready()}
            got = everyone(lambda p, views=views: ask(p, w.rules(p), views[p], w.schema(p)), list(views))
            order = list(got)
            w.rng.shuffle(order)
            for p in order:
                said, reply = got[p]
                w.used(p, reply.get("tokens") or 0)
                if said is None:
                    w.note("unreadable", by=p)
                    w.tell(p, "Your last reply could not be read, so nothing in it happened.")
                elif p in w.people():  # the boss may have sent them home a moment ago
                    w.act(p, said)
                turns.append({"day": w.day, "time": w.times[w.time], "person": p, "memory": w.memory[p],
                              **{k: reply.get(k) for k in ("reasoning", "tokens", "prompt_tokens", "cost", "finish")}})  # fmt: skip
            w.step()
            save({"identity": w.identity, "log": w.log, "turns": turns})
            if not w.people():
                break
    return w, turns


def world(name):
    arm, staffed, i = STUDY[name]
    return Costly(i + 1, 2, staffed, **ARMS[arm])


def game(name, ledger, commit):
    w, folder = world(name), OUT / name
    arm, staffed, shift = STUDY[name]
    who = seats(w, shift)
    talkers = {m: Talker(m, ledger, folder / m) for m in FIVE}

    def save(state):
        write_json(folder / "game.json", {"name": name, "arm": arm, "commit": commit, "layers": 2, "staffed": staffed, "days": DAYS,
                                          "home": w.home, "seats": who, **state})  # fmt: skip
        n = Counter(r["kind"] for r in state["log"])
        print(f"{time.strftime('%T')} {name} day {w.day} {TIMES[w.time]}: {n['message']} messages, {n['deal']} deals, {n['line']} "
              f"line changes, {n['closed']} closed; ${ledger.total():.2f}", flush=True)  # fmt: skip

    play(w, DAYS, {p: talkers[m] for p, m in who.items()}, save)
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
    m, log, turns = er.measures(g), g["log"], g["turns"]
    books = [r for r in log if r["kind"] == "books"]
    bills = [r for r in log if r["kind"] == "bills"]
    by_day, given = Counter(), [r for r in log if r["kind"] == "given"]
    for t in turns:
        by_day[t["day"]] += t["tokens"] or 0
    served = [r["shops"] for r in log if r["kind"] == "sales"]
    m |= {
        "all_firms": round(mean(m["gain"].values()), 1),
        "thinking_bill": round(sum(b["thinking"] for b in bills) / 100, 1),
        "turns_taken": len(turns), "waits": sum(r["kind"] == "wait" for r in log),
        "tokens_by_day": [by_day[d] for d in sorted(by_day)],
        "budgets_proposed": sum(r["kind"] == "budget" for r in log),
        "last_budgets": {r["firm"]: r["tokens"] for r in given},
        "tokens_a_turn": round(mean(t["tokens"] or 0 for t in turns)),
        "opened": [(r["day"], r["firm"], r["line"]) for r in log if r["kind"] == "line" and r["do"] == "open"],
        "shut": [(r["day"], r["firm"], r["line"]) for r in log if r["kind"] == "line" and r["do"] == "close"],
        "lines_at_end": {f: b["lines"] for f, b in books[-1]["firms"].items() if b["open"]},
        "people_by_day": [sum(b["people"] for b in r["firms"].values() if b["open"]) for r in books],
        "last_prices": [round(s["price"] / 100, 2) for day in served[-3:] for s in day.values()],
        "words_a_message": round(mean([len(r["text"].split()) for r in log if r["kind"] == "message"] or [0])),
        "waste": sum(b["parts"] + b["goods"] for b in books[-1]["firms"].values()),
    }  # fmt: skip
    return m


def report():
    games = {n: measures(load(n)) for n in STUDY if (OUT / n / "game.json").exists()}
    arms = defaultdict(lambda: defaultdict(list))
    for n, m in games.items():
        a = arms[n if n.startswith("staff") else n.rsplit("-", 1)[0]]
        for k in ("all_firms", "thinking_bill", "turns_taken", "tokens_a_turn", "messages", "words_a_message", "deals", "sold", "unreadable", "cost"):
            a[k].append(m[k])
        for k, v in m["gain_by_layer"].items():
            a[k].append(v)
        a["shop_price"].append(m["shop_price"][1])
        a["closed"].append(len(m["closed"]))
        a["opened"].append(len(m["opened"]))
        a["more_than_one_line"].append(sum(len(x) > 1 for x in m["lines_at_end"].values()))
    return {"games": games, "arms": {a: {k: [round(mean(v), 2), v] for k, v in d.items()} for a, d in arms.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--run", nargs="*", choices=STUDY)
    action.add_argument("--report", action="store_true")
    action.add_argument("--read", choices=STUDY)
    parser.add_argument("--spend-approved", action="store_true")
    args = parser.parse_args()
    if args.report:
        print(json.dumps(report(), indent=1))
    elif args.read:
        print("\n".join(er.lines(load(args.read))))
    else:
        run(args.run or list(STUDY), args.spend_approved)


if __name__ == "__main__":
    main()
