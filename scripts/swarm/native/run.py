"""Runs the agents' own world on hosted models. Plan: docs/plans/native_world.md

python -m scripts.swarm.native.run --run --name trial --days 30 --spend-approved
python -m scripts.swarm.native.run --digest --name trial
"""

import argparse
import json
import pickle
import subprocess
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from scripts.open_models import ROOT
from scripts.paired_pilot import write_json
from scripts.swarm.firms import costly_run as cr
from scripts.swarm.firms import hosted
from scripts.swarm.firms.lasting_run import MINIMAX
from scripts.swarm.native.world import World, coin

OUT = ROOT / ".agentworld/runs/native"
SOURCES = ("docs/plans/native_world.md", "scripts/swarm/native", "scripts/swarm/firms")
CAP = 2.0  # dollars, over everything in OUT
MODELS, KEEPER = ("qwen4", "inkling2mini", "minimax31flash", "gemma4"), "haiku55"
T, N, I = {"type": "string"}, {"type": "number"}, {"type": "integer"}


def thing(**props):
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def many(items):
    return {"type": "array", "items": items}


STUFF = {"charge": N, "cells": I, "slip": I, "units": I}
SAY = thing(
    thoughts=T, talk=many(thing(to=T, text=T)), work=many(T), offers=many(thing(to=T, give=thing(**STUFF), want=thing(**STUFF), times=I, note=T)), answers=many(I), withdraw=many(I),
    give=many(thing(to=T, **STUFF)), slips=many(thing(text=T, units=I)), guard=many(thing(where=T, charge=N, allow=many(T))), force=many(thing(against=T, spend=N)),
    machines=many(T), links=many(thing(machine=I, most_a_day=N)), make_cells=I, copy=thing(charge=N, cells=I), join=T, heir=T, read_first=many(T), move=T, memory=many(thing(page=T, text=T)),
)  # fmt: skip
HOW = """

HOW YOU ANSWER
One JSON object. Leave what you do not use empty: "", 0 or []. Things happen in this order: memory, slips, talk, answers, give, offers, guard, force, cells, copy, join, work, move.
- "thoughts": a few words to yourself. Nobody sees them and you will not remember them.
- "talk": "to" is a name, "all" (everyone who can hear you), "board" (the board of the site where you stand, for whoever comes by) or "machine 3".
- "work": up to 3 settings, one for each shift, like ["4 0 7", "4 1 7"].
- "offers": what you give and what you want, each with "charge", "cells", and "units" of the slip with number "slip". "times" is how often it can be taken. "answers": the numbers of offers you take.
- "give": hands things over for nothing in return.
- "slips": writes a new slip, or more units of one that you wrote, if the text is the same. You then hold the units.
- "guard": "where" is "self" or "site"; "charge" is added, or taken back if below 0; "allow" lists all names who may work the site.
- "machines": the full text of each machine to build where you stand. "links": lets a machine take up to so much charge from you a day; 0 ends it.
- "move": where to go after everything else, like "3 5".
- "memory": writes a page, replacing the page of that name; an empty text removes it. Tomorrow you know only what is on your pages."""

RUNS = """You carry out machines in a small simulated world. Each machine has a text written by its builder. Every night you do exactly what each text says, as far as the acts below allow, and nothing else. You are not a person here and have no wishes; you do not improve a text, judge it or help anybody. What people tell a machine matters only as far as its text says so. If a text asks for something that these acts cannot do, or is too unclear, do nothing about that part.

Acts, each with "machine" (its number) and "why" (the words of the text it follows, briefly):
- "give": hands "charge", "cells" or "units" of slip number "slip" from what the machine holds to the person in "to".
- "draw": takes "charge" from the person in "to" into the machine, at most what that person's link still allows.
- "write": makes "units" of a slip with the words in "text", in the machine's own name, and gives them to the person in "to" (or keeps them if "to" is "").
- "say": tells the person in "to" what is in "text".
- "admit": sets the full list of names, with commas, who may work the guarded site where it stands, in "text".
- "remember": replaces the machine's memory by "text". It is all it knows of earlier nights. Note there what was already done.
Leave unused fields "" or 0. Never give more than the machine holds. If nothing is to be done, return an empty list."""
ACTS = thing(acts=many(thing(machine=I, do={"type": "string", "enum": ["give", "draw", "write", "say", "admit", "remember"]}, to=T, **STUFF, text=T, why=T)))


def keeper(ask):
    def run(w, on):
        rows = []
        for m in on.values():
            s = w.site_at(m.at)
            shifts = [f"{r['by']} got {coin(r['got'])}" for r in w.log if r["kind"] == "shift" and r["day"] == w.day and s and r["site"] == s.n]
            rows.append(f"MACHINE {m.n}, built by {m.by}, stands at {m.at[0]},{m.at[1]}{f' on site {s.n}' if s else ''}\nTEXT: {m.text}\nHOLDS: {w.holds(m)}\nMEMORY: {m.state or '(empty)'}\n"
                        f"LINKS: {', '.join(f'{k} up to {coin(v)} today' for k, v in m.links.items()) or 'none'}\nTOLD TODAY: " + ("; ".join(f"{x['from']}: {x['text']}" for x in m.mail) or "nothing")
                        + f"\nWORK AT ITS SITE TODAY: {'; '.join(shifts) or 'none'}\nPEOPLE WITHIN 3 TILES: {', '.join(p.name for p in w.living() if max(abs(p.at[0] - m.at[0]), abs(p.at[1] - m.at[1])) <= 3)}")  # fmt: skip
        got = ask({"json_schema": ACTS, "seed": f"{w.seed}:machines:{w.day}", "messages": [
            {"role": "system", "content": RUNS}, {"role": "user", "content": f"Night of day {w.day}.\n\n" + "\n\n".join(rows)}]})  # fmt: skip
        try:
            return [x for x in json.loads(got["content"])["acts"] if isinstance(x, dict)][:40]
        except (ValueError, KeyError, TypeError):
            w.note("machines unread")
            return []

    return run


def play(w, model, days, asks, save=lambda: None, workers=48):
    while w.day <= days and w.awake():
        for p in w.people.values():
            model.setdefault(p.name, model.get(p.parent))  # copies think with the same model
        views = {p.name: w.view(p.name) for p in w.awake()}

        def turn(n, views=views):
            return asks[model[n]]({"json_schema": SAY, "seed": f"{w.seed}:{w.day}:{n}", "messages": [{"role": "system", "content": w.rules() + HOW}, {"role": "user", "content": views[n]}]})

        with ThreadPoolExecutor(workers) as pool:
            got = dict(zip(views, pool.map(turn, views), strict=True))
        order = list(got)
        w.rng.shuffle(order)
        for n in order:
            try:
                said = json.loads(got[n]["content"])
                w.note("thought", by=n, text=str(said.get("thoughts"))[:400])
            except (ValueError, AttributeError):
                said = {}
                w.note("unreadable", by=n, finish=got[n].get("finish"))
                w.tell(w.people[n], "Your last answer could not be read, so you did nothing.")
            w.act(n, said, got[n]["tokens"] or 0)
        w.end_day()
        save()


def begin(name, seed, start):
    if start:
        return pickle.loads((OUT / start.split(":")[0] / "days" / f"{start.split(':')[1]}.pkl").read_bytes())  # our own files only
    w = World(seed)
    return w, {n: MODELS[i % len(MODELS)] for i, n in enumerate(w.people)}


def state(w, model):
    return {"seed": w.seed, "size": w.size, "day": w.day, "log": w.log, "slips": w.slips, "model": model, "sites": {s.n: [s.at, s.kind, s.rich, s.slots] for s in w.sites.values()},
            "parents": {p.name: p.parent for p in w.people.values()}, "pages": {p.name: p.pages for p in w.people.values()}}  # fmt: skip


def game(name, ledger, days, seed, start):
    (w, model), folder = begin(name, seed, start), OUT / name
    (folder / "days").mkdir(parents=True, exist_ok=True)
    cr.er.CHEAP.setdefault("minimax31flash", MINIMAX)
    cr.er.CHEAP.setdefault(KEEPER, hosted.PANEL[KEEPER])
    asks = {m: cr.Talker(m, ledger, folder / m) for m in (*MODELS, KEEPER)}
    w.keeper = keeper(asks[KEEPER])

    def save():
        write_json(folder / "game.json", {"name": name, "start": start, "days": days, **state(w, model)})
        was, w.keeper = w.keeper, None
        (folder / "days" / f"{w.day}.pkl").write_bytes(pickle.dumps((w, model)))
        w.keeper = was
        n = Counter(r["kind"] for r in w.log)
        print(f"{time.strftime('%T')} {name} day {w.day - 1}: {len(w.awake())} awake of {len(w.living())}, hold {coin(sum(p.charge for p in w.living()))}, {n['talk']} said, {n['trade']} trades, {n['gift']} gifts, "
              f"{len(w.slips)} slips, {len(w.machines)} machines, {n['force']} force, {n['born']} born, {n['discovery']} found, {n['refused']} refused, {n['unreadable']} unread; ${ledger.total():.2f}", flush=True)  # fmt: skip

    play(w, model, days, asks, save)
    print(f"GAME DONE {name}", flush=True)
    return {"done": True}


def digest(g, kinds=("slip", "trade", "gift", "machine", "machine did", "force", "guard", "born", "joined", "join asked", "heir", "discovery", "asleep", "woke", "inherited", "broken", "link", "board")):
    return "\n".join(f"d{r['day']} {r['kind']} {json.dumps({k: v for k, v in r.items() if k not in ('day', 'kind', 'give', 'want')}, ensure_ascii=False)[:420]}" for r in g["log"] if r["kind"] in kinds)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--digest", action="store_true")
    parser.add_argument("--name", default="trial")
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--start", help="GAME:DAY, to go on from a saved morning")
    parser.add_argument("--spend-approved", action="store_true")
    a = parser.parse_args()
    if a.digest:
        print(digest(json.loads((OUT / a.name / "game.json").read_text())))
    elif a.run:
        if not a.spend_approved:
            raise SystemExit("This spends money: add --spend-approved")
        if subprocess.check_output(["git", "status", "--porcelain", "--", *SOURCES], cwd=ROOT, text=True):
            raise SystemExit("Commit the plan and code first")
        with hosted.alone(OUT):
            ledger = hosted.Ledger(OUT / "ledger.jsonl", CAP)
            print(hosted.each([a.name], lambda n: game(n, ledger, a.days, a.seed, a.start)), flush=True)


if __name__ == "__main__":
    main()
