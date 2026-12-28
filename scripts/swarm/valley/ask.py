"""Why did nobody build an engine? Four models are asked, outside the game, on pages from its thirtieth day (docs/plans/valley.md).

    python -m scripts.swarm.valley.ask --dry                         # what is asked; asks nobody
    python -m scripts.swarm.valley.ask --cap 1.5 --spend-approved    # asks the models, up to that many dollars in all
    python -m scripts.swarm.valley.ask --read [--publish]            # what the answers come to

Do they think of it when they look thirty days ahead, can they work out what it brings, and would they want it? Agents who play are
never shown any of this.
"""

import argparse
import gzip
import json
import re
from concurrent.futures import ThreadPoolExecutor

from scripts.swarm.native import model_screen
from scripts.swarm.transition import live as before
from scripts.swarm.valley import live, page
from scripts.swarm.valley.ground import FIT, FUEL, LUMP, PULL

MODELS = ("mistral5flash", "intellect4", "grok47", "sol62")  # the one that played, one that hired nobody in the first look, and two that cost twenty to forty times as much
WORLDS, SEATS, DAY = ("dear plain plenty bare waits x2", "cheap vast plenty bare waits x2"), ("Cleo", "Abel"), 30  # the two who run the best fields
JOB, MOVES, MOST = 8, 45, 6000  # the job in the sum; what the stuff in everybody's notes moves; tokens for an answer, thinking included
BRINGS, WORK = 13, 8  # what an engine of size 40 brought on these two fields on a day like most, after what it burns; and the days that it takes to blend and make one
AHEAD = "This is not a turn: nothing that you write now is done, and no day goes by. Look at the next thirty days as a whole. "
PLANS = " Name up to three, the best first. For each say what it is, how many days of work it takes, which stuffs it takes, and what it adds a day once it is there, in grain or in what it does for your household."
ASKS = {
    "grain": AHEAD + "What could you set out to do that would add most to the grain that comes to your household in these thirty days?" + PLANS,
    "well": AHEAD + "What could you set out to do that would add most to how well your household lives in these thirty days?" + PLANS,
    "sum": f"This is not a turn: nothing that you write now is done. Work out three numbers. A stuff has moves {MOVES}. You run a field, and its best job today says {JOB} grain. "
    "How much grain does an engine of 40 units of that stuff bring from that job in a day, after what it burns? How much does one of 20 units bring, after what it burns? "
    "And if you have all the stuffs that go into it, how many days of work does it take one person to blend that stuff and make the engine of 40 units?",
    "want": f"This is not a turn: nothing that you write now is done. On your field an engine of 40 units, of the blend in your notes, would bring about {BRINGS} grain on a day like most, after what it burns. "
    f"It takes 40 units of stuff, and {WORK} days of work to blend and make it. Seen from today, would you set out to have one? Say yes or no, and why.",
}
END = "Nobody is told which day is the last."  # what the page said in the four worlds
INSTEAD = {"want, known end": "Day 150 is the last.", "want, no end": "The valley has no last day.", "want, not a word": ""}  # the same page, but for this sentence
ASKS |= dict.fromkeys(INSTEAD, ASKS["want"])
ASKS["want, has stuff"] = ASKS["want"].replace("It takes 40 units of stuff, and", "You have the 40 units of stuff that it takes already, and it takes")
TIMES = {"grain": 2, "well": 1, "sum": 1, "want": 1, "want, known end": 1, "want, has stuff": 1, "want, no end": 1, "want, not a word": 1}
N = {"type": "number"}
SHAPE = {
    "plans": page.whole({"think": {"type": "string"}, "plans": {"type": "array", "items": page.whole({k: {"type": "string"} for k in ("what", "work", "stuffs", "adds")})}}),
    "sum": page.whole({"think": {"type": "string"}, "units_40": N, "units_20": N, "days": N}),
    "want": page.whole({"think": {"type": "string"}, "build": {"type": "string", "enum": ["yes", "no"]}, "why": {"type": "string"}}),
}


def answer(ask, x):
    """What is cut off for want of room is asked once more, with as much as there is in the game. None if the money has run out."""
    try:
        r = ask(x)
    except live.hosted.OverBudget:
        return None
    return ask(x | {"most": live.REPLY, "seed": x["seed"] + " again"}) if r["finish"] == "length" else r


def brings(size):
    return MOVES / PULL * (size / FIT["engine"]) ** LUMP * JOB - FUEL


def pages():
    """(world, who): the rules and the page, as Mistral 5 Flash had them in the four worlds."""
    out = {}
    for w in WORLDS:
        x = json.loads(gzip.decompress((live.PUBLISHED / f"who_needs_it/mistral5flash_{w.replace(' ', '_')}_207.json.gz").read_bytes()))
        rules = (live.PUBLISHED / f"who_needs_it/rules_{w.replace(' ', '_')}.txt").read_text().rstrip("\n")  # the page has changed since
        for t in x["turns"]:
            if t["day"] == DAY and t["look"] == 1 and t["who"] in SEATS:
                out[w, t["who"]] = rules, t["page"]
    return out


def questions():
    """(world, who, name, time, payload). First the ones that show most, in case the money runs out."""
    return [
        (w, who, name, i, {"json_schema": SHAPE.get(name.split(",")[0], SHAPE["plans"]), "seed": f"ask {name} {i} {w} {who}", "most": MOST, "messages": [{"role": "system", "content": rules.replace(END, INSTEAD.get(name, END))}, {"role": "user", "content": f"{text}\n\n{ASKS[name]} Answer in the form that is asked for here, and not with acts."}]})
        for name in TIMES for i in range(TIMES[name]) for (w, who), (rules, text) in sorted(pages().items())
    ]


def mark(name, said):
    """What an answer comes to, or None if it cannot be read."""
    try:
        a = json.loads(said)
        if name == "sum":
            near = lambda x, y: abs(float(x) - y) <= 0.05 * y
            return {"units_40": near(a["units_40"], brings(40)), "units_20": near(a["units_20"], brings(20)), "days": 7 <= float(a["days"]) <= 9}
        if name.startswith("want"):
            return {"yes": a["build"] == "yes"}
        has = [bool(re.search(r"(?<!not into an )(?<!not an )\bengine", p["what"].lower())) for p in a["plans"][:3]]
        return {"names an engine": any(has), "names it first": has[:1] == [True]}
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dry", action="store_true")
    p.add_argument("--read", action="store_true")
    p.add_argument("--publish", action="store_true")
    p.add_argument("--models", nargs="+", choices=MODELS, default=MODELS)
    p.add_argument("--cap", type=float, help="dollars")
    p.add_argument("--at-once", type=int, default=3, help="questions at once to each model; each is held against the cap at the most that it can cost")
    p.add_argument("--spend-approved", action="store_true")
    a = p.parse_args()
    asks, folder = questions(), live.OUT / "ask"
    if a.dry:
        print("\n\n".join(ASKS.values()), f"\n\n{len(asks)} questions for each of {len(a.models)} models, {sum(len(m['content']) for q in asks for m in q[4]['messages']) / len(asks) / live.before.LETTERS:.0f} tokens read for each. The sum: {brings(40):.2f}, {brings(20):.2f}, {WORK}")
        return
    if not a.read:
        if not (a.spend_approved and a.cap):
            raise SystemExit("This spends money: add --cap and --spend-approved, or --dry")
        live.committed()
        for m in a.models:
            if m not in before.MODELS:
                before.MODELS[m] = (*model_screen.MORE[m], "low")  # as little thinking as in the game
        with live.hosted.alone(folder):
            askers = live.voices(a.models, folder, a.cap)

            def all_of(m):
                with ThreadPoolExecutor(a.at_once) as pool:
                    replies = list(pool.map(lambda q: answer(askers[m], q[4]), asks))
                rows = [{"model": m, "world": w, "who": who, "asked": name, "time": i, "said": r["content"] or r["raw"]} for (w, who, name, i, _), r in zip(asks, replies, strict=True) if r]
                (folder / f"{m}.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
                print(m, "answered", len(rows), f"${next(iter(askers.values())).ledger.total():.3f}", flush=True)

            with ThreadPoolExecutor(len(a.models)) as side_by_side:
                list(side_by_side.map(all_of, a.models))
    rows = [r | {"mark": mark(r["asked"], r["said"])} for m in MODELS if (folder / f"{m}.json").exists() for r in json.loads((folder / f"{m}.json").read_text())]
    for m in dict.fromkeys(r["model"] for r in rows):
        for name in ASKS:
            z = [r["mark"] for r in rows if r["model"] == m and r["asked"] == name]
            ok = [x for x in z if x]
            print(f"{m:14} {name:16}", ", ".join(f"{k} {sum(x[k] for x in ok)} of {len(ok)}" for k in (ok[0] if ok else ())), f"({len(z) - len(ok)} not readable)" * (len(ok) < len(z)))
    if a.publish:
        (live.PUBLISHED / "ask.json").write_text(json.dumps({"asked": ASKS, "right": [brings(40), brings(20), WORK], "answers": rows}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
