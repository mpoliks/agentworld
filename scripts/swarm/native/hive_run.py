"""Runs the world of swarms on hosted models. Plan: docs/plans/native_hive.md

python -m scripts.swarm.native.hive_run --run --spend-approved            # both games: "hive-many" and "hive-one"
python -m scripts.swarm.native.hive_run --run --only hive-many --days 3 --spend-approved
python -m scripts.swarm.native.hive_run --digest hive-many
python -m scripts.swarm.native.hive_run --maps 2-9 --spend-approved       # the repeat; the same line again goes on where it stopped
python -m scripts.swarm.native.hive_run --score 2-9
"""

import argparse
import json
import pickle
import subprocess
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product

from scripts.paired_pilot import write_json
from scripts.swarm.firms import costly_run as cr
from scripts.swarm.firms import hosted
from scripts.swarm.native.harsh import AIMS
from scripts.swarm.native.hive import Hive, coin
from scripts.swarm.native.run import OUT, ROOT, I, N, T, digest, many, thing

SOURCES = ("docs/plans/native_hive.md", "docs/plans/native_hive_repeat.md", "docs/plans/native_suite.md", "scripts/swarm/native", "scripts/swarm/firms")
MODEL, USUAL, CAP = "inkling2mini", 600, 1.5  # dollars for both games together, in a ledger of their own
GAMES = ("hive-many", "hive-one")
STUFF = many(thing(what=T, units=N))
ACTS = {
    "work": I, "move": T, "compose": many(thing(a=T, b=T, units=N, name=T)), "marks": many(T), "note": T, "remember": many(T), "strike_out": many(T), "say": T, "offers": many(thing(to=T, give=STUFF, want=STUFF, times=I, note=T)), "answers": many(I),
    "give": many(thing(to=T, things=STUFF)), "slips": many(thing(text=T, units=N)), "guard": many(thing(where=T, strength=N, allow=many(T))), "force": many(thing(against=T, aim={"type": "string", "enum": list(AIMS)}, spend=N)),
    "take": many(thing(**{"from": T, "things": STUFF})), "let_go": many(T), "open": many(T), "make_cells": I, "grow": I, "leave": T,
}  # fmt: skip
SAY = thing(**ACTS)
ORDERS = thing(orders=many({"type": "object", "properties": {"member": T, **ACTS}, "required": ["member"], "additionalProperties": False}))
HOW = """

HOW YOU ANSWER
One JSON object. Leave what you do not use empty: "", 0 or []. Things happen in this order: note, memory, slips, say, marks, answers, give, offers, letting go, taking, guard, force (what it does is settled at night), cells, growing, leaving, opening, compose, work, move.
- "work": 1 for a shift at the site where you stand, else 0. "compose": joins "units" of "a" with as many of "b"; "name" is what the new thing shall be called if nobody made it before. One piece of work a day, either way.
- "move": where to go after everything else, like "3 5".
- "marks": what to leave written where you stand. "note": your note to yourself; "" keeps the old one.
- "remember": lines to add to the swarm's memory, up to 160 characters each. "strike_out": lines to remove from it, word for word.
- "say": to members of other swarms in earshot.
- Lists of things are like [{"what": "amber", "units": 2.5}, {"what": "slip 4", "units": 10}].
- "offers": "to" is "anyone" or a member of another swarm; "answers": the numbers of offers you take. "give": hands things over for nothing in return.
- "guard": "where" is "self", "site" or a member's name; "allow" lists other swarms that may work the site.
- "force": "against" is a name, "self" (only to free yourself) or "site"; "aim" is one of the words above. "take": from the swarm of somebody you hold. "let_go": names.
- "open": names of things to take 1.00 of apart. "make_cells": 1 for a new cell. "grow": 1 for a new member.
- "leave": "" to stay, "alone" to be a swarm of your own, or the name of the swarm to join."""
HOW_ONE = HOW.replace('One JSON object. Leave what you do not use empty: "", 0 or [].', 'One JSON object with "orders": one entry for each member that shall do something, with its full name in "member" and only the fields you need. "You" below is that member.')


def ask_one(ask, w, system, user, schema, who):
    got = ask({"json_schema": schema, "seed": f"{w.seed}:{w.day}:{who}", "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})
    try:
        said = json.loads(got["content"])
        return (said if isinstance(said, dict) else None), got
    except ValueError:
        return None, got


def play(w, ask, days, one_mind, save=lambda: None, workers=48):
    rules = w.rules(one_mind) + (HOW_ONE if one_mind else HOW)
    while w.day <= days and w.awake():
        said, used = {}, Counter()
        if one_mind:
            jobs = {s.name: [p for p in w.body(s) if p.awake] for s in w.alive()}
            jobs = {n: b for n, b in jobs.items() if b}
            views = {n: w.whole_view(w.swarms[n]) + f"\n\nWHAT YOUR {len(b)} MEMBERS THAT ARE AWAKE SEE\n\n" + "\n\n".join(w.own_view(p) for p in b) for n, b in jobs.items()}
        else:
            views = {p.name: w.view(p.name) for p in w.awake()}
        with ThreadPoolExecutor(workers) as pool:
            got = dict(zip(views, pool.map(lambda n, v=views, d=w.day: ask_one(ask, w, rules, v[n], ORDERS if one_mind else SAY, n), views), strict=True))
        for n, (x, reply) in got.items():
            tokens = reply.get("tokens") or 0
            if x is None:
                w.note("unreadable", by=n, finish=reply.get("finish"))
            if one_mind:
                rows = x.get("orders") if x else []
                rows = {str(r.get("member")): r for r in rows if isinstance(r, dict)} if isinstance(rows, list) else {}
                for p in jobs[n]:
                    said[p.name] = {k: v for k, v in rows.get(p.name, {}).items() if k != "member"}
            else:
                said[n], used[n] = x or {}, tokens
            w.note("tokens", by=n, tokens=tokens)
        order = list(said)
        w.rng.shuffle(order)
        for n in order:
            # one mind is charged as if each member thought as long as is usual, so that both pay alike in the world
            w.act(n, said[n], 1.0 if one_mind else used[n] / USUAL)
        w.end_day()
        save()


def state(w):
    return {"seed": w.seed, "size": w.size, "day": w.day, "log": w.log, "slips": w.slips, "types": w.types, "sites": {s.n: [s.at, s.kind, s.rich, s.slots] for s in w.sites.values()},
            "law": [[*k, *v] for k, v in w.law.items()], "lines": {s.name: s.lines for s in w.swarms.values()}, "notes": {p.name: p.note for p in w.people.values()}}  # fmt: skip


def game(name, ledger, days, seed, start=None, workers=48, player=None):
    folder = OUT / name
    w = pickle.loads((folder / "days" / f"{start}.pkl").read_bytes()) if start else Hive(seed)  # our own files only
    (folder / "days").mkdir(parents=True, exist_ok=True)
    ask = cr.Talker(MODEL, ledger, folder / MODEL)

    def save():
        write_json(folder / "game.json", {"name": name, "days": days, "model": MODEL, **state(w)})
        (folder / "days" / f"{w.day}.pkl").write_bytes(pickle.dumps(w))
        n = Counter(r["kind"] for r in w.log)
        bodies = ", ".join(f"{s.name} {sum(p.awake for p in w.body(s))}/{len(w.body(s))} with {coin(round(w.power(s)))}" for s in w.alive()[:6])
        print(f"{time.strftime('%T')} {name} day {w.day - 1}: {bodies}; {len(w.alive())} swarms, {n['mark']} marks, {n['talk']} said, {n['trade']} trades, {n['gift']} gifts, {len(w.types) - 4} things known, "
              f"deepest {max(k['level'] for k in w.types.values())}, {n['force']} force, {n['ended']} ended, {n['left']} left, {n['born']} born, {n['refused']} refused, {n['unreadable']} unread; ${ledger.total():.2f}", flush=True)  # fmt: skip

    if player:
        player(w, ask, days, save, workers)
    else:
        play(w, ask, days, name.startswith("hive-one"), save, workers)
    print(f"GAME DONE {name}", flush=True)
    return {"done": True}


COUNTS = {"force": "force", "trades": "trade", "gifts": "gift", "left": "left", "unreadable": "unreadable"}
KINDS = ("memory", "struck out", "talk", "offer", "trade", "gift", "slip", "composed", "guard", "force", "ended", "held", "freed", "torn", "taken", "left", "born", "wrecked", "ground fails")


def last_morning(folder):
    days = [int(p.stem) for p in (folder / "days").glob("*.pkl")]
    return max(days, default=None)


def maps(seeds, ledger, days, workers):
    """Both games on each map, one map after the other. A game that was cut off goes on from its last saved morning."""
    for seed in seeds:
        names = [f"{g}-s{seed}" for g in GAMES]
        todo = {n: last_morning(OUT / n) for n in names}
        todo = {n: d for n, d in todo.items() if not d or not over(n, days)}
        if todo:
            got = hosted.each(list(todo), lambda n, seed=seed, todo=todo: game(n, ledger, days, seed, todo[n], workers))
            if any("done" not in x for x in got.values()):
                raise SystemExit(f"Stopped on map {seed}: {got}\nNothing is lost. Give the same command again to go on.")


def over(name, days):
    """Finished: all days played, or nobody left awake."""
    d = last_morning(OUT / name)
    return bool(d) and (d > days or not pickle.loads((OUT / name / "days" / f"{d}.pkl").read_bytes()).awake())


def measure(name, days=30):
    folder = OUT / name
    g = json.loads((folder / "game.json").read_text())
    log = g["log"]
    last = [r for r in log if r["kind"] == "day"]
    replies = [json.loads(x)["reply"] for x in (folder / MODEL / "replies.jsonl").open()]
    store = sum(n * g["types"][t]["strength"] for held in last[-1]["swarms"].values() for t, n in held.items() if t in g["types"]) / 100
    return {"member_days": sum(up for r in last for _, _, up in r["people"].values()),
            "awake_last_day": sum(up for _, _, up in last[-1]["people"].values()) if len(last) == days else 0,
            "days": len(last), "store_at_end": round(store, 1), **{k: sum(r["kind"] == v for r in log) for k, v in COUNTS.items()},
            "cost": round(sum(x["cost"] or 0 for x in replies), 4)}  # fmt: skip


def flips(diff):
    """Exact two-sided sign-flip test."""
    every = [abs(sum(a * d for a, d in zip(f, diff, strict=True))) >= abs(sum(diff)) for f in product((1, -1), repeat=len(diff))]
    return sum(every) / len(every)


def score(seeds, days=30):
    """Member-days awake on each map and an exact two-sided sign-flip test of the mean difference, many minus one."""
    rows = {}
    for seed in seeds:
        if not all(over(f"{g}-s{seed}", days) for g in GAMES):
            return {"unfinished": seed}
        row = {}
        for g in GAMES:
            row[g] = measure(f"{g}-s{seed}", days)
        rows[seed] = row
    diff = [row[GAMES[0]]["member_days"] - row[GAMES[1]]["member_days"] for row in rows.values()]
    return {"maps": rows, "difference": diff, "mean": sum(diff) / len(diff), "p": flips(diff)}


def span(text):
    a, _, b = text.partition("-")
    return list(range(int(a), int(b or a) + 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--digest")
    parser.add_argument("--maps", type=span, help="play both games on these seeds, like 2-9")
    parser.add_argument("--score", type=span, help="score finished maps into outputs/native/hive-repeat.json")
    parser.add_argument("--cap", type=float, default=12.0, help="with --maps: stop before the total spent there could pass this many dollars")
    parser.add_argument("--only", choices=GAMES)
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--start", type=int, help="with --only: go on from the saved morning of this day")
    parser.add_argument("--workers", type=int, default=48, help="calls at once; each reserves credit until it is answered")
    parser.add_argument("--spend-approved", action="store_true")
    a = parser.parse_args()
    if a.digest:
        print(digest(json.loads((OUT / a.digest / "game.json").read_text()), KINDS))
    elif a.score:
        got = score(a.score, a.days)
        if "maps" in got:
            write_json(ROOT / "outputs/native/hive-repeat.json", got)
        print(json.dumps(got, indent=1))
    elif a.run or a.maps:
        if not a.spend_approved:
            raise SystemExit("This spends money: add --spend-approved")
        if subprocess.check_output(["git", "status", "--porcelain", "--", *SOURCES], cwd=ROOT, text=True):
            raise SystemExit("Commit the plan and code first")
        if a.maps:
            with hosted.alone(OUT / "hive-maps"):
                maps(a.maps, hosted.Ledger(OUT / "hive-maps" / "ledger.jsonl", a.cap), a.days, a.workers)
            print("ALL MAPS DONE", flush=True)
            return
        with hosted.alone(OUT / "hive"):
            ledger = hosted.Ledger(OUT / "hive" / "ledger.jsonl", CAP)
            print(hosted.each([a.only] if a.only else list(GAMES), lambda n: game(n, ledger, a.days, a.seed, a.start if a.only else None, a.workers)), flush=True)


if __name__ == "__main__":
    main()
