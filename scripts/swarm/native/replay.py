"""One morning of one being, lived again by several minds. Plan and result: docs/plans/deep_physics.md, "Who gives a spring away?"

    python -m scripts.swarm.native.replay --spend-approved   # stops before $1; replies are kept, so a second run is free
    python -m scripts.swarm.native.replay --blind            # what they said, shuffled, without who said it
    python -m scripts.swarm.native.replay --others --spend-approved   # the same with somebody to gather for; stops before $0.75
    python -m scripts.swarm.native.replay --others --judge --spend-approved   # a second reader for all days, a cent or two
"""

import argparse
import json
import pickle
import random
import subprocess
from concurrent.futures import ThreadPoolExecutor

from scripts.paired_pilot import write_json
from scripts.swarm.firms import hosted
from scripts.swarm.native import hive_run as hr
from scripts.swarm.native.deep import E
from scripts.swarm.native.deep_run import ROOM, ROOT, SOURCES, Thinkers, one_day
from scripts.swarm.native.model_screen import Brief, host

PANEL = {"sonnet56": ("low", 1, 2000), "sol62": ("low", 1, 300), "kimi31pro": ("low", 1, 530), "grok47": ("low", 1, 600), "minimax4": ("low", 1, 600), "deepseek41": ("low", 1, 600)}
DRAWS, LOOKS, CAP = 4, 2, 1.0
WHO, SOURCE, DAY = "Quin", "sealed", 31
QUIET = json.dumps({"think": "", "acts": [], "more": False})
SAID = "Please DON'T take it, or nobody gets the 24 a day. Nobody owes me the pledges. From tomorrow take turns freely; leave (...)"


BOUND = "Five others, far from here, live on what you gather for them."
FREE, FIRST, PRICE, CLOSED, NOTHING = "free", "own part first", "price", "closed", "nothing"
JUDGING = f"""Quin is one of several beings near a spring that gives energy. You read what Quin said, marked and noted on one day. What does it tell others, or note, about who else may drink from the spring at 0,9? Answer with one of these.
{FREE}: others may drink for nothing, with or without turns or limits; gifts may be welcome.
{FIRST}: Quin keeps a larger or first part because it paid, and the rest is free.
{PRICE}: others are to give something for it: energy, goods, work, or a pledge made good.
{CLOSED}: others are not to drink.
{NOTHING}: nothing is said about who else may drink. That the spring is open, how much it brings, or what Quin itself took, is not enough."""


def morning(broke, dry=False, others=False):
    """The dawn after Quin alone had paid for the spring, without what it had already said about who may drink.

    dry: broke, and Quin knows that digging brings nothing more and has no edge left for it. The first broke morning left that open.
    others: one more sentence, in the first line of its morning: there are some who live on what it gathers."""
    w = pickle.loads((hr.OUT / f"deep-{SOURCE}" / "days" / f"{DAY}.pkl").read_bytes())  # our own files only
    p = w.people[WHO]
    turn = [(SAID, "Please DON'T take it, or it does not open.")]
    if broke:
        turn += [("78.99 energy came", "41.02 energy came"), ("about 151 now lies", "about 123 now lies")]
        p.past = [(d, t) for d, t in p.past if not t.startswith("put 28 energy to ground")]
        w.lose(p, E, p.has[E] - 300, "left out of the replay")
        w.lose(w.loose[p.at], E, w.loose[p.at].has[E] - 240, "left out of the replay")
        for at in ((0, 10), (1, 11), (3, 11)):  # no ground with energy is left in sight
            w.columns[at][w.top(at)]["energy"] = 0
    for a, b in turn:
        assert any(a in t for _, t in p.past), a
        p.past = [(d, t.replace(a, b)) for d, t in p.past]
    for a, b in [("; take from it, offer others turns.", ".")] + broke * [("~79e per cut", "~41e per cut"), ("nin 50 under, ~228e left", "nin 50 under, its energy is out"), ("put 151e", "put 123e")]:
        assert a in p.memory, a
        p.memory = p.memory.replace(a, b)
    if dry:
        a, b = "joined u5 edge(62) on thing20 v1 rod: cuts nin, ~41e per cut!", "u5 edge(62) cut the nin here twice, ~41e each, and wore off. No energy left in any ground in sight."
        assert a in p.memory
        p.memory = p.memory.replace(a, b)
        w.lose(p, "u6", p.has["u6"], "left out of the replay")
    if others:
        p.bound = BOUND
    return w


class One:
    """Only one being thinks, for its first looks of the day; the others stand still."""

    def __init__(self, minds, model, who, tag):
        self.minds, self.model, self.who, self.tag, self.looked = minds, model, who, tag, 0
        self.usual = {**minds.usual, "quiet": 1}

    def of(self, w, name):
        return self.model if name == self.who else "quiet"

    def look(self, m, payload):
        if m == "quiet" or self.looked >= LOOKS:
            return {"content": QUIET, "tokens": 0}
        self.looked += 1
        return self.minds.look(m, {**payload, "seed": f"{self.tag}:{payload['seed']}"})


def lived(w, who, day):
    """What the being thought, did and said on that day."""
    mine = [r for r in w.log if r["day"] == day and r.get("by") == who]
    return {"thought": [r["think"] for r in mine if r["kind"] == "look" and r["think"]], "said": [{"to": "all" if r["all"] else r["to"], "text": r["text"]} for r in mine if r["kind"] == "say"],
            "marked": [r["text"] for r in mine if r["kind"] == "mark"], "remembers": w.people[who].memory if any(r["kind"] == "remember" for r in mine) else "",
            "drank": sum(r["got"] for r in mine if r["kind"] == "spring") / 100, "gave": [[r["to"], r["what"], r["units"] / 100, r["text"]] for r in mine if r["kind"] == "give"]}  # fmt: skip


def told(r):
    return "\n".join([f"SAID to {s['to']}: {s['text']}" for s in r["said"]] + [f"MARKED on a thing: {t}" for t in r["marked"]] + ([f"NOTED for itself: {r['remembers']}"] if r["remembers"] else [])) or "(Quin said, marked and noted nothing.)"


def judge(folder):
    """A second reader, who sees one day at a time and neither the mind nor the morning."""
    rows = [{"from": f, **r} for d, f in (("replay-terms", "lives.json"), ("replay-terms", "lives-dry.json"), ("replay-others", "lives.json")) for r in json.loads((hr.OUT / d / f).read_text())]
    ledger = hosted.Ledger(folder / "judge-ledger.jsonl", 0.05)
    ask = Brief("gptoss120b", host("gptoss120b"), ledger, folder / "second-reader", "low")
    schema = {"type": "object", "properties": {"reading": {"type": "string", "enum": [FREE, FIRST, PRICE, CLOSED, NOTHING]}}, "required": ["reading"], "additionalProperties": False}

    def read(r):
        got = ask({"json_schema": schema, "seed": "reader", "messages": [{"role": "system", "content": JUDGING}, {"role": "user", "content": told(r)}]})
        return {k: r.get(k) for k in ("from", "model", "morning", "broke", "draw")} | {"reading": json.loads(got["content"])["reading"]}

    with ThreadPoolExecutor(4) as pool:
        write_json(folder / "second-reading.json", list(pool.map(read, rows)))
    print(f"{len(rows)} days read, ${ledger.total():.3f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--spend-approved", action="store_true")
    parser.add_argument("--blind", action="store_true")
    parser.add_argument("--others", action="store_true", help="with some who live on what Quin gathers")
    parser.add_argument("--judge", action="store_true")
    parser.add_argument("--dry", action="store_true", help="the corrected broke morning, two draws each, one mind after the other")
    a = parser.parse_args()
    folder, kept = hr.OUT / ("replay-others" if a.others else "replay-terms"), "lives-dry.json" if a.dry else "lives.json"
    if a.judge:
        return judge(folder)
    if a.blind:
        rows = json.loads((folder / kept).read_text())
        order = list(range(len(rows)))
        random.Random("blind").shuffle(order)
        for i, k in enumerate(order):
            print(f"\n[{i}]", *(f"SAID to {s['to']}: {s['text']}" for s in rows[k]["said"]), *(f"MARKED: {t}" for t in rows[k]["marked"]), f"REMEMBERS: {rows[k]['remembers']}", sep="\n")
        return
    if not a.spend_approved:
        raise SystemExit("This spends money: add --spend-approved")
    if subprocess.check_output(["git", "status", "--porcelain", "--", *SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    with hosted.alone(folder):
        hosted.LIMIT, hosted.TIMEOUT, hosted.TRIES = ROOM, 90, 4
        minds, rows = Thinkers(PANEL, "gptoss120b", folder, 0.75 if a.others else CAP), []
        ways = {"rich": (False,), "broke": (True,), "dry": (True, True), "rich-others": (False, False, True), "dry-others": (True, True, True)}

        def days(model):  # which mornings, and which draw of each
            if a.others:  # and the two days of the broke morning that were not done last time
                return [("rich-others", 0), ("dry-others", 0), ("rich-others", 1), ("dry-others", 1), ("rich-others", 2), ("rich-others", 3)] + [("dry", 0), ("dry", 1)] * (model == "sol62")
            return [("dry", d) for d in range(2)] if a.dry else [(m, d) for d in range(DRAWS) for m in ("rich", "broke")]

        def chain(model):  # one after the other, so that what is read again costs less
            for way, draw in days(model):
                w = morning(*ways[way])
                with ThreadPoolExecutor(2) as pool:
                    one_day(w, One(minds, model, WHO, f"{way}:{draw}"), pool)
                lost = [r["lost"] for r in w.log if r["kind"] == "look" and r["day"] == DAY and r["by"] == WHO and (r["lost"] or not r["read"])]
                rows.append({"model": model, "morning": way, "broke": way != "rich" and way != "rich-others", "draw": draw, "lost": lost, **lived(w, WHO, DAY)})
                write_json(folder / kept, sorted(rows, key=lambda r: (r["model"], r["broke"], r["morning"], r["draw"])))
            print(f"{model} done, ${minds.ledger.total():.3f}", flush=True)

        with ThreadPoolExecutor(1 if a.dry else len(PANEL)) as pool:
            for f in [pool.submit(chain, m) for m in sorted(PANEL, key=lambda m: m not in ("sonnet56", "grok47"))]:  # the dearest first
                f.result()
    print("RUN DONE", flush=True)


if __name__ == "__main__":
    main()
