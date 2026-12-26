"""Hosted models living in the deep world. Design: docs/plans/deep_physics.md

python -m scripts.swarm.native.deep_run --script             # free: what scripts do from the same start
python -m scripts.swarm.native.deep_run --sixth --spend-approved   # the workshop of now; the earlier ones are played at the commits the plan names
python -m scripts.swarm.native.deep_run --other-law --spend-approved   # one week twice from one saved morning, with and without a change of law
python -m scripts.swarm.native.deep_run --marks --spend-approved   # from the same morning, with marks that last
python -m scripts.swarm.native.deep_run --strong --spend-approved   # the same with stronger minds
python -m scripts.swarm.native.deep_run --score workshop-2 --to 10
"""

import argparse
import json
import pickle
import random
import re
import subprocess
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from statistics import median

from scripts.paired_pilot import write_json
from scripts.swarm.firms import hosted
from scripts.swarm.native import hive_run as hr
from scripts.swarm.native.deep import PAST, SEE, Deep, E
from scripts.swarm.native.matter import LAYERS, OPEN_FIRE
from scripts.swarm.native.model_screen import Brief
from scripts.swarm.native.run import ROOT, N, T, many, thing
from scripts.swarm.native.sandbox_run import STEPS, THINK, Minds, Room, host

SOURCES = ("docs/plans/deep_physics.md", "scripts/swarm/native", "scripts/swarm/firms")
DOES = ("move", "cut", "take", "put", "blend", "join", "part", "write", "look", "say", "remember", "test", "copy", "merge")


def says(does):
    return thing(think=T, acts=many(thing(do={"type": "string", "enum": list(does)}, on=T, what=T, units=N, **{"with": T}, text=T)), more={"type": "boolean"})


MARKING = '\n- mark: "on" is a thing in reach, or a stuff you hold, of which 0.10 is used; "text" is what is cut into it.'  # only where marks last
HOW = f"""

HOW YOU LIVE A DAY
You get up to {STEPS} looks a day. Answer each with one JSON object: "think" is for yourself, a few sentences at most; "acts" are done in order, up to 10; "more" is true if you want to see what came of them and act again today, false to end your day. Every act has "do", "on", "what", "units", "with" and "text"; leave what does not apply as "" or 0. A part of a thing is written like "thing 3 part 0".
- move: "on" is like "3 5".
- cut: "on" is "ground", a being, or a thing or part of one; "with" a thing you carry, or "" for bare hands.
- take: "what" is energy, a stuff or a thing; "units"; "on" is where from: "ground" or a thing. put: the same, and "on" is where to: "ground", a being or a thing; "text" goes with it if you like.
- blend: "what" is like "2 abc, 1.5 xyz"; "units" is the heat; "with" is the fuel, or ""; "on" is the thing the fire is held in, or ""; "text" is what you call what comes of it.
- join: "what" lists parts as stuff, shape and units, like "abc rod 1; xyz sheet 2.5"; "with" lists the joints by the numbers of the parts, from 0, like "0-1, 1-2"; "text" is what you call it. With "on" a thing, the new parts go onto it and are numbered on from its last. With "on" a part, "what" its stuff and "units", that part gets more of the same.
- part: "on" is the part that is taken off. write: "on" is the part, "text" what is written on it.
- look: "on" is a thing or a stuff in reach.
- say: "on" is a name, or "all" for all near; "text". remember: "text" becomes your whole memory, so repeat in it what you want to keep. Of earlier days you know only what is in it and, from the last {PAST} days, what you did yourself and what you were given, which you are shown each morning.
- test: "text" is code to run for yourself; you see what it prints.
- copy: "units" of energy the copy starts with. merge: "on" is a being."""


def plain(a):
    """What a mind wrote, in the terms of the world."""
    do, on, what, n, by, text = (a.get(k, "") for k in ("do", "on", "what", "units", "with", "text"))
    on, what, by = (" ".join(str(v).split()) for v in (on, what, by))
    where, which = on, None
    if m := re.fullmatch(r"(thing \d+),? part (\d+)", on, re.IGNORECASE):
        where, which = m[1], int(m[2])
    by = re.sub(r"^(thing \d+),? part \d+$", r"\1", by, flags=re.IGNORECASE)
    x = {"do": do}
    if do == "move":
        x["to"] = [int(v) for v in re.findall(r"-?\d+", on)]
    elif do == "cut":
        x |= {"on": where or "ground", "which": which, "with": by}
    elif do == "take":
        x |= {"what": what, "units": n or 1, "from": where or "ground", "which": which}
    elif do == "put":
        x |= {"what": what, "units": n, "to": where or "ground", "which": which, "text": text}
    elif do == "blend":
        of = Counter()
        for one in filter(None, re.split(r"[,;]", what)):
            k, t = one.strip().split(" ", 1)
            of[t.strip()] += float(k)
        x |= {"of": dict(of), "heat": n, "fuel": by, "in": where, "name": text}
    elif do == "join":
        if which is not None:
            x |= {"onto": where, "which": which, "units": n}
        else:
            parts = []
            for one in filter(None, re.split(r"[;,]", what)):
                *t, shape, k = one.split()
                parts.append([" ".join(t), shape, float(k)])
            x |= {"onto": where, "parts": parts, "joins": [[int(i), int(j)] for i, j in re.findall(r"(\d+)\s*-\s*(\d+)", by)], "name": text}
    elif do == "part":
        x |= {"of": where, "which": which if which is not None else ""}
    elif do == "write":
        x |= {"on": where, "which": which if which is not None else 0, "text": text}
    elif do == "look":
        x["at"] = where
    elif do == "mark":
        x |= {"on": re.sub(r"^[\d.]+ ", "", where or what), "text": text}
    elif do == "say":
        x |= {"to": [] if on.lower() in ("", "all") else [v.strip() for v in on.split(",")], "text": text}
    elif do == "remember":
        x["text"] = text
    elif do == "test":
        x["code"] = text
    elif do == "copy":
        x["units"] = n
    elif do == "merge":
        x["to"] = on
    return x


def act(w, n, a):
    try:
        x = plain(a)
    except (ValueError, TypeError, AttributeError):
        w.note("refused", by=n, what=a.get("do"), why="could not be read")
        return "Not done: it was unclear. Look again at how that act is written."
    return w.act(n, x)


def workshop(seed, people):
    """All start in the middle, twelve within sight of each other, and more on as much more ground."""
    w, r = Deep(seed, people=people), random.Random(seed)
    far = round((5 * (people / 12) ** 0.5 - 1) / 2)
    for p in w.living():
        p.at = tuple(w.size // 2 + r.randint(-far, far) for _ in range(2))
    return w


ROOM = 6000  # tokens for one look, thinking and answer
ENOUGH = "\n\nYou have thought about this for as long as one look allows. Your thoughts ended like this:\n(...) {}\n\nNow answer with the JSON object, from what you have thought."


class Look(Room):
    def body(self, payload):
        got = {**super().body(payload), "max_tokens": ROOM}
        if self.host.model.startswith("anthropic/"):  # the rules are the same for all, and this maker has to be asked to keep them at hand; what is read stays the same
            for m in (got["messages"][0], got["messages"][-1]):
                m["content"] = [{"type": "text", "text": m["content"], "cache_control": {"type": "ephemeral"}}]
        return got


class Thinkers(Minds):
    """Minds that get to answer even when their thinking has run out of room."""

    def __init__(self, panel, judge, folder, cap, seed=0):
        super().__init__(panel, judge, folder, cap, seed)
        self.ask = {m: Look(m, host(m), self.ledger, folder / m, v[0]) for m, v in panel.items()}
        # gpt-oss cannot be told not to think
        self.answer = {m: Brief(m, host(m), self.ledger, folder / f"{m}-answer", "low" if m.startswith("gptoss") else "none") for m in panel}

    def look(self, m, payload):
        got = self.ask[m](payload)
        if got.get("finish") != "length":
            return got
        *before, last = payload["messages"]
        last = {**last, "content": last["content"] + ENOUGH.format(" ".join((got.get("reasoning") or got.get("raw") or "").split())[-2500:])}
        more = self.answer[m]({**payload, "seed": payload["seed"] + ":answer", "messages": [*before, last]})
        return {**more, "tokens": got["tokens"] + more["tokens"], "cost": (got.get("cost") or 0) + (more.get("cost") or 0), "ran_out": True}


def one_day(w, minds, pool):
    marks = getattr(w, "marks", False)
    rules, say = w.rules() + HOW + MARKING * marks, says(DOES + ("mark",) * marks)
    talk = {p.name: [{"role": "system", "content": rules}, {"role": "user", "content": w.view(p.name)}] for p in w.living() if p.awake}
    for look in range(1, STEPS + 1):
        def ask(n, look=look):
            try:
                return minds.look(minds.of(w, n), {"json_schema": say, "seed": f"deep:{w.seed}:{w.day}:{look}:{n}", "messages": talk[n]})
            except hosted.Refused:
                raise
            except RuntimeError as e:
                if "OverBudget" in type(e).__name__ or "no reply after" not in str(e):
                    raise
                return {"content": "", "tokens": 0, "lost": str(e)[:200]}

        names = list(talk)
        got = dict(zip(names, pool.map(ask, names), strict=True))
        w.rng.shuffle(names)
        for n in names:
            p, reply = w.people[n], got[n]
            try:
                x = json.loads(reply["content"])
                acts, more = [a for a in x["acts"] if isinstance(a, dict)][:10], bool(x["more"])
            except (ValueError, KeyError, TypeError):
                x, acts, more = {}, [], False
            tokens = reply.get("tokens") or 0
            w.note("look", by=n, look=look, tokens=tokens, cost=reply.get("cost") or 0, think=str(x.get("think", ""))[:600], read=bool(x), lost=reply.get("lost"), ran_out=bool(reply.get("ran_out")))
            w.lose(p, E, min(p.has[E], round(THINK / STEPS * tokens / minds.usual[minds.of(w, n)])), "thinking")
            came = [f"{i}. {a.get('do')}: {act(w, n, a)}" for i, a in enumerate(acts, 1)]
            if not more or look == STEPS or p.gone:
                talk.pop(n)
                continue
            news, p.news = p.news[-12:], []
            talk[n] += [{"role": "assistant", "content": reply["content"]},
                        {"role": "user", "content": "WHAT CAME OF IT\n" + ("\n".join(came) or "You did nothing.") + ("\n\nMEANWHILE\n" + "\n".join(f"- {t}" for t in news) if news else "")
                         + f"\n\nYou are at {p.at[0]},{p.at[1]} and hold {p.has[E] / 100:.2f} energy" + "".join(f", {k / 100:.2f} {t}" for t, k in p.has.items() if k and t != E) + f". Pieces of work left: {p.works:g}. Look {look + 1} of {STEPS} today."}]  # fmt: skip
        if not talk:
            break
    w.end_day()


def branch(name, source, day, law=None, said=None, marks=False, sealed=None):
    """A second history from one morning of another run on: the same beings, things and debts.

    law: the property that blending now turns otherwise, and which draw of a new law. None leaves the law as it was.
    marks: whether words cut into things last, show whose hand cut them and go where the thing goes.
    sealed: springs that open for a price, as Deep.seal takes them.
    said: a run that starts from the same morning. As long as a being sees the same as there, it answers the same."""
    to = hr.OUT / f"deep-{name}"
    if (to / "days").exists():
        return
    w = pickle.loads((hr.OUT / f"deep-{source}" / "days" / f"{day}.pkl").read_bytes())  # our own files only
    w.steady, w.marks = False, marks  # no branch is told that it always goes the same way
    if law:
        w.other_law(*law)
    if sealed:
        w.seal(**sealed)
    for f in (hr.OUT / f"deep-{said}").glob("*/replies.jsonl") if said else ():
        (to / f.parent.name).mkdir(parents=True)
        (to / f.parent.name / f.name).write_bytes(f.read_bytes())
    (to / "days").mkdir(parents=True)
    (to / "days" / f"{day}.pkl").write_bytes(pickle.dumps(w))


def play(name, days, people, seed, panel, cap, tries=3):
    folder = hr.OUT / f"deep-{name}"
    with hosted.alone(folder):
        (folder / "days").mkdir(exist_ok=True)
        hosted.LIMIT, hosted.TIMEOUT, hosted.TRIES = ROOM, 90, tries
        minds = Thinkers(panel, "gptoss120b", folder, cap, seed)
        last = hr.last_morning(folder)
        w = pickle.loads((folder / "days" / f"{last}.pkl").read_bytes()) if last else workshop(seed, people)  # our own files only
        with ThreadPoolExecutor(64) as pool:
            while w.day <= days and any(p.awake for p in w.living()):
                t, day = time.time(), w.day
                one_day(w, minds, pool)
                (folder / "days" / f"{w.day}.pkl").write_bytes(pickle.dumps(w))
                write_json(folder / "game.json", {"name": name, "days": days, "panel": panel, "seed": seed, "minds": {n: minds.of(w, n) for n in w.people}, "stuffs": {k: {"has": {a: round(b) for a, b in s.has.items()}, "steps": s.depth, "layer": s.layer} for k, s in w.stuffs.items()}, "log": w.log})
                n = Counter(r["kind"] for r in w.log if r["day"] == day)
                print(f"{time.strftime('%T')} {name} day {day}: {sum(p.awake for p in w.living())} awake of {len(w.living())}, {sum(p.has[E] for p in w.living()) / 100:.0f} energy held; {n['cut ground']} cuts, {n['spring']} springs, {n['blend']} blends, {n['join']} joins, {n['write']} texts, {n['ran']} ran, {n['say']} said, {n['give']} gifts, "
                      f"{n['cut being'] + n['cut thing']} other cuts, {n['refused']} refused, {len(w.stuffs)} stuffs; {time.time() - t:.0f} s, ${minds.ledger.total():.3f}", flush=True)  # fmt: skip
    print("RUN DONE", flush=True)


def score(log, stuffs):
    """What the plan asks of the workshop, counted the same way for models and scripts."""
    blends, raw = [r for r in log if r["kind"] == "blend"], {k for k, s in stuffs.items() if s["steps"] == 0}
    first, used = {}, set()
    for r in log:
        parts = r["of"] if r["kind"] == "blend" else [t for t, _, _ in r["parts"]] if r["kind"] == "join" else []
        used |= {(r["by"], t) for t in parts if t in first and first[t] != r["by"]}
        if r["kind"] == "blend" and r["out"] not in raw:
            first.setdefault(r["out"], r["by"])
    looks, days = [r for r in log if r["kind"] == "look"], [r for r in log if r["kind"] == "day"]
    dug = Counter(r["layer"] for r in log if r["kind"] == "cut ground")
    made = [t for t in stuffs if t in first]
    return {
        "awake_at_end": sum(v[1] for v in days[-1]["people"].values()), "living_at_end": len(days[-1]["people"]), "read": round(sum(r["read"] for r in looks) / len(looks), 3) if looks else None,
        "blends": len(blends), "beings_that_blended": len({r["by"] for r in blends}), "blends_with_something_made": round(sum(any(t not in raw for t in r["of"]) for r in blends) / max(1, len(blends)), 2), "most_steps": max((stuffs[t]["steps"] for t in made), default=0),
        "hardest_raw_on_top": max(s["has"]["hard"] for s in stuffs.values() if s["layer"] == 0), "hardest_made": max((stuffs[t]["has"]["hard"] for t in made), default=0),
        "beings_that_used_what_another_first_made": len({n for n, _ in used}), "cuts_by_layer": dict(sorted(dug.items())), "ground_cuts_with_an_edge": sum(r["kind"] == "cut ground" and "with" in r for r in log), "energy_from_the_ground": round(sum(r["energy"] for r in log if r["kind"] == "cut ground") / 100), "energy_from_springs": round(sum(r["got"] for r in log if r["kind"] == "spring") / 100),
        "things": sum(r["kind"] == "join" and not r["onto"] for r in log), "things_that_acted": len({r["number"] for r in log if r["kind"] == "ran" and any(not d.startswith("not done") for d in r["did"])}), "refused": sum(r["kind"] == "refused" for r in log), "dollars": round(sum(r["cost"] for r in looks), 3),
    }  # fmt: skip


def tries(seed, lives=101, most=400):
    """How many blends a blind tinkerer needs, from the stuffs on top around the start, for an edge that opens the next layer."""
    w = workshop(seed, 12)
    mid, got = w.size // 2, []
    near = {w.column((x, y))[0]["stuff"] for x in range(mid - SEE, mid + SEE + 1) for y in range(mid - SEE, mid + SEE + 1)}
    r = random.Random(f"tries {seed}")
    for _ in range(lives):
        pool, n = [w.stuffs[t] for t in sorted(near)], 0
        while n < most and pool[-1].has["hard"] <= LAYERS[1]:
            n += 1
            hot = OPEN_FIRE + min(max(s.has["burns"] for s in pool), max(s.has["melts"] for s in pool))
            pool.append(w.law.work([(s, r.choice((20, 33, 50, 67, 80))) for s in r.sample(pool, min(len(pool), r.choice((2, 2, 3))))], r.randint(0, int(hot))))
        got.append(n)
    return median(got), seed


def script(seed, people, days, way):
    from scripts.swarm.native import deep_check as dc

    w, r, shared, own = workshop(seed, people), random.Random(f"{seed} {way}"), dc.Know(), {}
    for _ in range(days):
        for p in r.sample(w.living(), len(w.living())):
            if p.awake:
                dc.help_others(w, p)
                dc.tinker(w, p, shared if way == dc.WAYS[2] else own.setdefault(p.name, dc.Know()), r)
        w.end_day()
    return score(w.log, {k: {"has": {a: round(b) for a, b in s.has.items()}, "steps": s.depth, "layer": s.layer} for k, s in w.stuffs.items()})


SEEDS = range(901, 922)  # the second workshop is held in the middle one of these, by tries()
# the first workshop is kept as it was played, at commit 05a410a, under the laws of then
# a mind: (how hard it thinks, how many beings, tokens of a usual look)
WORKSHOP = {"days": 10, "people": 12, "seed": 803, "cap": 0.5, "panel": {"kimi31pro": ("low", 1, 410), "deepseek41": ("low", 5, 1290), "inkling2mini": ("low", 3, 175), "gptoss120b": ("low", 2, 430), "qwen4": ("none", 1, 275)}}
SECOND = {**WORKSHOP, "seed": 911, "cap": 0.26, "panel": {"deepseek41": ("low", 6, 1290), "inkling2mini": ("low", 3, 175), "gptoss120b": ("low", 2, 430), "qwen4": ("none", 1, 275)}}


THIRD = {**SECOND, "days": 25, "cap": 0.25}  # the same world and minds, with what the plan calls the three changes; played at commit d5c3414
FOURTH = {**SECOND, "seed": 902, "days": 25, "cap": 0.25}  # the next harder world after the middle one, and nobody loses a day to long thinking; played at commit d82d489
FIFTH = {**FOURTH, "people": 36, "cap": 0.75, "panel": {m: (e, 3 * n, t) for m, (e, n, t) in SECOND["panel"].items()}}  # three times as many; stopped on day 12 for a fault in the law, played at commit 9d59f55
SIXTH = FOURTH  # the fourth again, under the mended law

BRANCH = {**SECOND, "days": 19, "cap": 0.08}  # a week from the thirteenth morning of the third workshop

STRONG = {**SECOND, "days": 25, "cap": 9.8, "panel": {"sonnet56": ("low", 4, 2000), "sol62": ("low", 4, 300), "kimi31pro": ("low", 4, 530)}}  # the same morning with marks, and stronger minds
SEALS = {"sizes": [(6000, 900), (12000, 2400)], "near": 5}
SEALED = {**STRONG, "days": 39, "cap": 5.0, "tries": 6}  # two weeks from where the stronger minds stopped, with two sealed springs


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pick", action="store_true")
    parser.add_argument("--script", action="store_true")
    parser.add_argument("--sixth", action="store_true")
    parser.add_argument("--other-law", action="store_true")
    parser.add_argument("--marks", action="store_true")
    parser.add_argument("--strong", action="store_true")
    parser.add_argument("--sealed", action="store_true")
    parser.add_argument("--score")
    parser.add_argument("--to", type=int, default=999, help="score only the days up to this one")
    parser.add_argument("--spend-approved", action="store_true")
    a = parser.parse_args()
    if a.pick:
        with ProcessPoolExecutor(3) as pool:
            rows = sorted(pool.map(tries, SEEDS))
        print("tries a blind tinkerer needs, world by world:", rows, "\nthe middle one:", rows[len(rows) // 2])
    elif a.script:
        for way in ("tinker alone", "tinker and share"):
            print(way, json.dumps(script(SECOND["seed"], SECOND["people"], SECOND["days"], way)))
    elif a.score:
        g = json.loads((hr.OUT / f"deep-{a.score}" / "game.json").read_text())
        print(json.dumps(score([r for r in g["log"] if r["day"] <= a.to or (r["kind"] == "day" and r["day"] == a.to + 1)], g["stuffs"]), indent=1))
    elif a.sixth or a.other_law or a.marks or a.strong or a.sealed:
        if not a.spend_approved:
            raise SystemExit("This spends money: add --spend-approved")
        if subprocess.check_output(["git", "status", "--porcelain", "--", *SOURCES], cwd=ROOT, text=True):
            raise SystemExit("Commit the plan and code first")
        if a.sixth:
            play("workshop-6", **SIXTH)
        elif a.marks:
            branch("marks", "workshop-3", 13, marks=True)
            play("marks", **{**BRANCH, "days": 25, "cap": 0.14})
        elif a.strong:
            branch("marks-strong", "workshop-3", 13, marks=True)
            play("marks-strong", **STRONG)
        elif a.sealed:
            branch("sealed", "marks-strong", 26, marks=True, sealed=SEALS)
            play("sealed", **SEALED)
        else:
            branch("law-as-before", "workshop-3", 13)
            play("law-as-before", **BRANCH)
            branch("other-law", "workshop-3", 13, law=("hard", 1), said="law-as-before")
            play("other-law", **BRANCH)


if __name__ == "__main__":
    main()
