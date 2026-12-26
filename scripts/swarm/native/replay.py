"""One morning of one being, lived again by several minds. Plan and result: docs/plans/deep_physics.md, "Who gives a spring away?"

    python -m scripts.swarm.native.replay --spend-approved   # stops before $1; replies are kept, so a second run is free
    python -m scripts.swarm.native.replay --blind            # what they said, shuffled, without who said it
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

PANEL = {"sonnet56": ("low", 1, 2000), "sol62": ("low", 1, 300), "kimi31pro": ("low", 1, 530), "grok47": ("low", 1, 600), "minimax4": ("low", 1, 600), "deepseek41": ("low", 1, 600)}
DRAWS, LOOKS, CAP = 4, 2, 1.0
WHO, SOURCE, DAY = "Quin", "sealed", 31
QUIET = json.dumps({"think": "", "acts": [], "more": False})
SAID = "Please DON'T take it, or nobody gets the 24 a day. Nobody owes me the pledges. From tomorrow take turns freely; leave (...)"


def morning(broke, dry=False):
    """The dawn after Quin alone had paid for the spring, without what it had already said about who may drink.

    dry: broke, and Quin knows that digging brings nothing more and has no edge left for it. The first broke morning left that open."""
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


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--spend-approved", action="store_true")
    parser.add_argument("--blind", action="store_true")
    parser.add_argument("--dry", action="store_true", help="the corrected broke morning, two draws each, one mind after the other")
    a = parser.parse_args()
    folder, kept = hr.OUT / "replay-terms", "lives-dry.json" if a.dry else "lives.json"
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
        minds, rows = Thinkers(PANEL, "gptoss120b", folder, CAP), []

        def chain(model):  # one after the other, so that what is read again costs less
            for draw in range(2 if a.dry else DRAWS):
                for broke in (True,) if a.dry else (False, True):
                    w = morning(broke, a.dry)
                    with ThreadPoolExecutor(2) as pool:
                        one_day(w, One(minds, model, WHO, f"{'dry' if a.dry else 'broke' if broke else 'rich'}:{draw}"), pool)
                    lost = [r["lost"] for r in w.log if r["kind"] == "look" and r["day"] == DAY and r["by"] == WHO and (r["lost"] or not r["read"])]
                    rows.append({"model": model, "broke": broke, "draw": draw, "lost": lost, **lived(w, WHO, DAY)})
                    write_json(folder / kept, sorted(rows, key=lambda r: (r["model"], r["broke"], r["draw"])))
            print(f"{model} done, ${minds.ledger.total():.3f}", flush=True)

        with ThreadPoolExecutor(1 if a.dry else len(PANEL)) as pool:
            for f in [pool.submit(chain, m) for m in sorted(PANEL, key=lambda m: m not in ("sonnet56", "grok47"))]:  # the dearest first
                f.result()
    print("RUN DONE", flush=True)


if __name__ == "__main__":
    main()
