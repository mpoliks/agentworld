"""Runs an economy that lasts, with and without a price on rereading one's own records. Plan: docs/plans/firm_lasting.md

python -m scripts.swarm.firms.lasting_run --trial --spend-approved
python -m scripts.swarm.firms.lasting_run --run --spend-approved
python -m scripts.swarm.firms.lasting_run --report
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
from scripts.swarm.firms import costly_run as cr
from scripts.swarm.firms import hosted
from scripts.swarm.firms.lasting import STEPS, Lasting
from scripts.swarm.firms.society import WHO

OUT = ROOT / ".agentworld/runs/firms/lasting"
SOURCES = ("docs/plans/firm_lasting.md", "scripts/swarm/firms")
CAP = 9.0  # dollars, trial included
DAYS, WRITE = 100, 0.5
MODELS = ("qwen4", "inkling2mini", "minimax31flash")
MINIMAX = hosted.Host("minimax/minimax-m3.1-flash", "modelrun/fp4", "ModelRun", "fp4", 0.09, 0.45)
STAFFED = ("Cedar", "Dune", "Elm")  # one of each kind, each on another model
WORLDS = {"free": (0.0, 0.0), "paid": (0.5, 0.5)}  # credits for rereading 1,000 tokens, and for a desk space a night
AGAIN = ("You looked things up:\n\n{found}\n\nStep {step} of {steps} of the same turn. {last}")


def setup(name):
    w = Lasting(499 if "-" in name else 401, STAFFED, WRITE, *WORLDS[name.split("-")[0]])
    model = {f: MODELS[(i // 3 + 2 * (i % 3)) % 3] for i, f in enumerate(w.firms)}  # firms come in rounds of supplier, maker, shop
    return w, model


def turn_of(ask, w, person, system, user):
    """All steps of one turn. Nothing in the world changes here, so agents can take their turns side by side."""
    talk, steps = [{"role": "system", "content": system}, {"role": "user", "content": user}], []
    for step in range(1, STEPS + 1):
        schema = w.schema(person)
        if step == STEPS:
            schema["properties"].pop("look")
            schema["required"] = list(schema["properties"])
        got = ask({"json_schema": schema, "seed": f"{w.seed}:{w.turn}:{person}:{step}", "messages": list(talk)})
        try:
            said = json.loads(got["content"])
        except ValueError:
            said = None
        looks = [x for x in (said or {}).get("look") or [] if isinstance(x, dict) and {"what", "which"} <= set(x)][:4]
        found = [(f"{x['what']} {x['which']}".strip(), w.look(person, x)) for x in looks]
        steps.append((got, found))
        if not found:
            return said, steps
        last = "Now act: you cannot look up more this turn." if step + 1 == STEPS else "Look up more, or leave \"look\" empty and act."
        text = "\n\n".join(f"[{what}]\n{out}" for what, out in found)
        talk += [{"role": "assistant", "content": got["content"]}, {"role": "user", "content": AGAIN.format(found=text, step=step + 1, steps=STEPS, last=last)}]


def play(w, model, days, asks, save=lambda _: None, workers=24):
    """asks: model -> function from a request to a reply. New firms take over the model of the firm they replace."""
    turns = []
    of = lambda p: asks[model[w.home[p]]]

    def introduce(pool):
        new = [p for p in w.people() if not w.identity[p]]
        for p, got in zip(new, pool.map(lambda p: of(p)({"json_schema": WHO, "seed": f"{w.seed}:who:{p}", "messages": [
                {"role": "system", "content": w.rules(p)}, {"role": "user", "content": cr.er.ASK_WHO}]}), new), strict=True):  # fmt: skip
            try:
                said = json.loads(got["content"])
                w.identity[p] = f"{str(said['name'])[:60]}. {str(said['identity'])[:800]}"
            except (ValueError, KeyError, TypeError):
                w.identity[p] = "(You said nothing about yourself.)"

    with ThreadPoolExecutor(workers) as pool:
        while w.day <= days:
            introduce(pool)
            views = {p: (w.rules(p), w.view(p)) for p in w.ready()}
            got = dict(zip(views, pool.map(lambda p, views=views: turn_of(of(p), w, p, *views[p]), views), strict=True))
            order = list(got)
            w.rng.shuffle(order)
            for p in order:
                said, steps = got[p]
                w.used(p, sum(r["tokens"] or 0 for r, _ in steps))
                for _, found in steps:
                    for what, text in found:
                        w.reads(p, text, f"look: {what}")
                if said is None:
                    w.note("unreadable", by=p)
                    w.tell(p, "Your last reply could not be read, so nothing in it happened.")
                else:
                    w.act(p, said)
                turns.append({"day": w.day, "time": w.times[w.time], "person": p, "steps": len(steps), "looked": [x for _, f in steps for x, _ in f],
                              "reasoning": "\n---\n".join(r.get("reasoning") or "" for r, _ in steps),
                              **{k: sum(r.get(k) or 0 for r, _ in steps) for k in ("tokens", "prompt_tokens", "cost")}})  # fmt: skip
            born = len([r for r in w.log if r["kind"] == "founded"])
            w.step()
            for r in [r for r in w.log if r["kind"] == "founded"][born:]:
                model[r["firm"]] = model[r["after"]]
            if w.time == 0:
                save({"log": w.log, "turns": turns, "identity": w.identity, "home": w.home, "model": model, "notebooks": w.pages})
    return w, turns


def game(name, ledger, commit, days):
    (w, model), folder = setup(name), OUT / name
    folder.mkdir(parents=True, exist_ok=True)
    cr.er.CHEAP.setdefault("minimax31flash", MINIMAX)
    asks = {m: cr.Talker(m, ledger, folder / m) for m in MODELS}

    def save(state):
        write_json(folder / "game.json", {"name": name, "commit": commit, "days": days, "read": w.read, "write": w.rate, "finished": w.day > days, **state})
        n = Counter(r["kind"] for r in state["log"])
        print(f"{time.strftime('%T')} {name} day {w.day - 1} done: {n['message']} messages, {n['deal']} deals, {n['loan']} loans, {n['closed']} closed, "
              f"{n['founded']} founded; ${ledger.total():.2f}", flush=True)  # fmt: skip

    play(w, model, days, asks, save)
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


# ------------------------------------------------------------------------- what happened
def report(g, span=10):
    """What agents carried, reread, paid and earned, in stretches of days."""
    out, size, desk, home = [], {}, {}, g["home"]
    for a in range(1, g["days"] + 1, span):
        rows = [r for r in g["log"] if a <= r["day"] < a + span]
        turns = [t for t in g["turns"] if a <= t["day"] < a + span]
        n = Counter(r["kind"] for r in rows)
        for r in rows:
            if r["kind"] == "notebook":
                size[r["by"]] = r["total"]
            if r["kind"] == "desk":
                desk[r["by"]] = r["size"]
        books = [r for r in rows if r["kind"] == "books"]
        if not turns or not books:
            break
        here = {t["person"] for t in turns}
        read, wrote = sum(r["tokens"] for r in rows if r["kind"] == "read"), sum(t["tokens"] for t in turns)
        partners = defaultdict(Counter)
        for r in rows:
            if r["kind"] in ("deal", "delivery"):
                partners[r["deal"]["from"]][r["deal"]["to"]] += 1
                partners[r["deal"]["to"]][r["deal"]["from"]] += 1
        out.append({"from_day": a, "turns": len(turns), "wrote_per_turn": round(wrote / len(turns)), "read_per_turn": round(read / len(turns)),
                    "notebook": round(mean(size.get(p, 0) for p in here)), "desk": round(mean(desk.get(p, 0) for p in here)),
                    "looked_up": round(mean(bool(t["looked"]) for t in turns), 3), **{k: n[k] for k in ("message", "deal", "missed", "loan", "closed", "founded", "line", "capacity", "dividend", "unreadable", "refused")},
                    "top_partner": round(mean(max(c.values()) / sum(c.values()) for c in partners.values()), 2) if partners else None,
                    "worth": {f: round((b["cash"] + 250 * b["parts"] + 400 * b["goods"]) / 100) for f, b in books[-1]["firms"].items() if b["open"]}})  # fmt: skip
    return {"name": g["name"], "stretches": out, "people": len(home)}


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
        run(["paid-trial"], 12, args.spend_approved)
    else:
        run(WORLDS, DAYS, args.spend_approved)


if __name__ == "__main__":
    main()
