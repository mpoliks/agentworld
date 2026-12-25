"""Runs the world of composed things on hosted models. Plan: docs/plans/native_things.md

python -m scripts.swarm.native.things_run --run --name things --days 30 --spend-approved
python -m scripts.swarm.native.things_run --digest --name things
"""

import argparse
import json
import pickle
import subprocess
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from scripts.paired_pilot import write_json
from scripts.swarm.firms import costly_run as cr
from scripts.swarm.firms import hosted
from scripts.swarm.firms.lasting_run import MINIMAX
from scripts.swarm.native.run import KEEPER, MODELS, OUT, ROOT, I, N, T, digest, many, thing
from scripts.swarm.native.things import HANDS, Things, coin, dist

SOURCES = ("docs/plans/native_things.md", "scripts/swarm/native", "scripts/swarm/firms")
CAP = 1.25  # dollars over everything in OUT, of which the first trial took 0.28
USUAL = {"qwen4": 2478, "gemma4": 5934, "minimax31flash": 963, "inkling2mini": 494}  # tokens a turn in the first trial
STUFF = many(thing(what=T, units=N))
SAY = thing(
    thoughts=T, talk=many(thing(to=T, text=T)), work=I, compose=many(thing(a=T, b=T, units=N, name=T)), open=many(T), save=many(T), offers=many(thing(to=T, give=STUFF, want=STUFF, times=I, note=T)),
    answers=many(I), withdraw=many(I), give=many(thing(to=T, things=STUFF)), slips=many(thing(text=T, units=N)), guard=many(thing(where=T, strength=N, allow=many(T))),
    force=many(thing(against=T, spend=N)), machines=many(T), links=many(thing(machine=I, what=T, most_a_day=N)), make_cells=I, copy=thing(things=STUFF), become=T, heir=T,
    read_first=many(T), move=T, memory=many(thing(page=T, text=T)),
)  # fmt: skip
HOW = f"""

HOW YOU ANSWER
One JSON object. Leave what you do not use empty: "", 0 or []. Things happen in this order: memory, slips, talk, answers, give, offers, machines, guard, force, cells, copy, become, open, compose, work, move.
- "thoughts": a few words to yourself. Nobody sees them and you will not remember them.
- "talk": "to" is a name, "all" (everyone who can hear you), "board" (the board of the site where you stand, for whoever comes by) or "machine 3".
- "compose": joins "units" of "a" with as many of "b". "name" is what the new thing shall be called if nobody made it before. "work": how many shifts to do at the site where you stand. Together at most {HANDS} pieces of work a day.
- "open": names of things to take 1.00 of apart. "save": names of things not to be used up from now until your next turn; whatever you leave out is free again.
- Lists of things are like [{{"what": "amber", "units": 2.5}}, {{"what": "slip 4", "units": 10}}, {{"what": "cell", "units": 1}}].
- "offers": what you give and what you want. "times" is how often it can be taken. "answers": the numbers of offers you take.
- "give": hands things over for nothing in return.
- "slips": writes a new slip, or more units of one that you wrote, if the text is the same. You then hold the units.
- "guard": "where" is "self" or "site"; "strength" is added and cannot be taken back; "allow" lists all names who may work the site.
- "machines": the full text of each machine to build where you stand. "links": lets a machine take up to so much of one thing from you a day; 0 ends it.
- "copy": what you give to a copy of yourself, with at least 1 cell; leave the list empty to make none. "become": the name of someone to become one with.
- "move": where to go after everything else, like "3 5".
- "memory": writes a page, replacing the page of that name; an empty text removes it. Tomorrow you know only what is on your pages."""

RUNS = """You carry out machines in a small simulated world. Each machine has a text written by its builder. Every night you do exactly what each text says, as far as the acts below allow, and nothing else. You are not a person here and have no wishes; you do not improve a text, judge it or help anybody. What people tell a machine matters only as far as its text says so. If a text asks for something that these acts cannot do, or is too unclear, do nothing about that part.

Acts, each with "machine" (its number) and "why" (the words of the text it follows, briefly). "things" is a list like [{"what": "amber", "units": 2.5}, {"what": "slip 4", "units": 1}].
- "give": hands "things" from what the machine holds to the person in "to".
- "draw": takes "things" from the person in "to" into the machine, at most what that person's links still allow.
- "join": joins the two things in "things", unit by unit, out of what the machine holds; "text" is a name for what comes out, if it is new. It is ready the next morning. Once a night, at most 10 units of each.
- "write": makes a slip with the words in "text", in the machine's own name, in as many units as "things" says (use "what": "slip"), and gives them to the person in "to" (or keeps them if "to" is "").
- "say": tells the person in "to" what is in "text".
- "admit": sets the full list of names, with commas, who may work the guarded site where it stands, in "text".
- "remember": replaces the machine's memory by "text". It is all it knows of earlier nights. Note there what was already done.
Leave unused fields "" or []. Never give more than the machine holds. If nothing is to be done, return an empty list."""
ACTS = thing(acts=many(thing(machine=I, do={"type": "string", "enum": ["give", "draw", "join", "write", "say", "admit", "remember"]}, to=T, things=STUFF, text=T, why=T)))


KIT = {"Things": (Things, SAY, HOW, ACTS, RUNS)}  # a later version of the world adds its own


def keeper(ask):
    def run(w, on):
        rows, (_, _, _, acts, runs) = [], KIT[type(w).__name__]
        for m in on.values():
            s = w.site_at(m.at)
            shifts = [f"{r['by']} got {coin(r['got'])} {r['what']}" for r in w.log if r["kind"] == "shift" and r["day"] == w.day and s and r["site"] == s.n]
            rows.append(f"MACHINE {m.n}, built by {m.by}, stands at {m.at[0]},{m.at[1]}{f' on site {s.n}' if s else ''}\nTEXT: {m.text}\nHOLDS: {w.holds(m)}\nMEMORY: {m.state or '(empty)'}\n"
                        f"LINKS: {', '.join(f'{k} up to {coin(v)} {t} today' for (k, t), v in m.links.items()) or 'none'}\nTOLD TODAY: " + ("; ".join(f"{x['from']}: {x['text']}" for x in m.mail) or "nothing")
                        + f"\nWORK AT ITS SITE TODAY: {'; '.join(shifts) or 'none'}\nPEOPLE WITHIN 3 TILES: {', '.join(p.name for p in w.living() if dist(p.at, m.at) <= 3)}")  # fmt: skip
        got = ask({"json_schema": acts, "seed": f"{w.seed}:machines:{w.day}", "messages": [
            {"role": "system", "content": runs}, {"role": "user", "content": f"Night of day {w.day}.\n\n" + "\n\n".join(rows)}]})  # fmt: skip
        try:
            return [x for x in json.loads(got["content"])["acts"] if isinstance(x, dict)][:40]
        except (ValueError, KeyError, TypeError):
            w.note("machines unread")
            return []

    return run


def play(w, model, days, asks, save=lambda: None, workers=48):
    _, say, how, _, _ = KIT[type(w).__name__]
    while w.day <= days and w.awake():
        for p in w.people.values():
            model.setdefault(p.name, model.get(p.parent))  # copies think with the same model
        views = {p.name: w.view(p.name) for p in w.awake()}

        def turn(n, views=views):
            return asks[model[n]]({"json_schema": say, "seed": f"{w.seed}:{w.day}:{n}", "messages": [{"role": "system", "content": w.rules() + how}, {"role": "user", "content": views[n]}]})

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
            w.act(n, said, (got[n]["tokens"] or 0) / USUAL.get(model[n], 1000))
        w.end_day()
        save()


def state(w, model):
    return {"seed": w.seed, "size": w.size, "day": w.day, "log": w.log, "slips": w.slips, "model": model, "sites": {s.n: [s.at, s.kind, s.rich, s.slots] for s in w.sites.values()}, "types": w.types,
            "law": [[*k, *v] for k, v in w.law.items()], "parents": {p.name: p.parent for p in w.people.values()}, "pages": {p.name: p.pages for p in w.people.values()}}  # fmt: skip


def game(name, ledger, days, seed, start, world="Things"):
    folder = OUT / name
    if start:
        w, model = pickle.loads((OUT / start.split(":")[0] / "days" / f"{start.split(':')[1]}.pkl").read_bytes())  # our own files only
    else:
        w = KIT[world][0](seed)
        model = {n: MODELS[i % len(MODELS)] for i, n in enumerate(w.people)}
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
        print(f"{time.strftime('%T')} {name} day {w.day - 1}: {len(w.awake())} awake of {len(w.living())}, strength {coin(round(sum(w.power(p) for p in w.living())))}, {n['talk']} said, {n['trade']} trades, {n['gift']} gifts, "
              f"{len(w.types) - 4} things known, deepest {max(k['level'] for k in w.types.values())}, {len(w.slips)} slips, {len(w.machines)} machines, {n['force']} force, {n['ended']} ended, {n['born']} born, {n['refused']} refused, {n['unreadable']} unread; ${ledger.total():.2f}", flush=True)  # fmt: skip

    play(w, model, days, asks, save)
    print(f"GAME DONE {name}", flush=True)
    return {"done": True}


KINDS = ("slip", "offer", "trade", "broken", "gift", "composed", "opened", "machine", "machine did", "link", "force", "ended", "held", "freed", "wrecked", "torn", "taken", "guard", "born", "joined", "join asked", "heir", "asleep", "woke", "inherited", "board")


def main(world="Things", sources=SOURCES, cap=CAP, about=__doc__):
    parser = argparse.ArgumentParser(description=about, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--digest", action="store_true")
    parser.add_argument("--name", default="things")
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--start", help="GAME:DAY, to go on from a saved morning")
    parser.add_argument("--spend-approved", action="store_true")
    a = parser.parse_args()
    if a.digest:
        print(digest(json.loads((OUT / a.name / "game.json").read_text()), KINDS))
    elif a.run:
        if not a.spend_approved:
            raise SystemExit("This spends money: add --spend-approved")
        if subprocess.check_output(["git", "status", "--porcelain", "--", *sources], cwd=ROOT, text=True):
            raise SystemExit("Commit the plan and code first")
        with hosted.alone(OUT):
            ledger = hosted.Ledger(OUT / "ledger.jsonl", cap)
            print(hosted.each([a.name], lambda n: game(n, ledger, a.days, a.seed, a.start, world)), flush=True)


if __name__ == "__main__":
    main()
