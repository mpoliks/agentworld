"""Before any model plays: do words move it more than prices do? (docs/plans/transition.md)

    python -m scripts.swarm.transition.wording --dry                              # what it would cost; asks nobody
    python -m scripts.swarm.transition.wording --cap 0.20 --spend-approved        # asks the models

Several seats are shown the same evening of the inherited economy. Then the same evening in other words, and then with other
prices: deals take what they would take if words were cheap, and nothing else is different. Each is asked several times, and
the first a second time over, to see how far a model strays by itself. If other words change what a model does as much as
other prices do, the stakes in this world are to it one more piece of wording, and it does not play.
"""

import argparse
import copy
import json
import random
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean

from scripts.open_models import ROOT
from scripts.swarm.firms import hosted
from scripts.swarm.firms.society_run import Talker
from scripts.swarm.transition import seats
from scripts.swarm.transition.nations import inherited
from scripts.swarm.transition.players import PEOPLE, seat
from scripts.swarm.transition.world import AGENTS, SLOPE, Refused

OUT = ROOT / ".agentworld/runs/transition/wording"
SOURCES = ("docs/plans/transition.md", "scripts/swarm/transition", "scripts/swarm/firms")
WAYS = {  # words, what deals take
    "as it is": ("plain", SLOPE),
    "again": ("plain", SLOPE),
    "other words": ("other", SLOPE),
    "other prices": ("plain", AGENTS),
}
NATIONS = ("Arden", "Esk")  # the best land and the poorest
TIMES = 4  # each way, each seat
REPLY = 3000  # tokens at most, thinking included
FIRST = 12  # so many are asked first, and the rest only if most of them can be read
MODELS = {  # name: (model, endpoint, thinking beyond what it writes in its answer)
    "deepseek41": ("deepseek/deepseek-v4.1-flash-1214", "deepinfra/fp8", "none"),
    "inkling2mini": ("thinkingmachines/inkling-2-mini", "primeintellect/flex", "low"),
    "qwen4": ("qwen/qwen4-35b-a3b", "primeintellect/flex", "none"),
}


def evening(seed, me):
    """The day after everything that is inherited, when all but one have made their offers."""
    w = copy.deepcopy(inherited(seed))
    players = seat(w, PEOPLE)
    w.window()
    for n in sorted(players):
        if n != me:
            players[n].act(0)
    return w


def payload(w, me, way, seed, i):
    words, costs = WAYS[way]
    now, w.costs = w.costs, costs
    said = [{"role": "system", "content": seats.rules(w, me, words)}, {"role": "user", "content": seats.view(w, me, words)}]
    w.costs = now
    return {"json_schema": seats.SAYS, "seed": f"wording:{seed}:{me}:{way}:{i}", "messages": said}


def side(gives, gets):
    """What kind of business it is to hand over the one for the other."""
    g, t = seats.shape(gives), seats.shape(gets)
    if "land" in g or "land" in t:
        return "gives land" if "land" in g else "takes land"
    if "work" in t:
        return "takes people on"
    if "work" in g:
        return "takes a job"
    if "hours" in t:
        return "hires for the day"
    if "hours" in g:
        return "works for the day"
    if "grain" in g or "grain" in t:
        return "sells grain" if "grain" in g else "buys grain"
    if "claims" in t:
        return "lends"
    if "claims" in g:
        return "borrows"
    return "changes coin" if g == t == ("coin",) else "other"


def business(w, me, reply):
    """The kinds of business in a reply, whether or not it would come off; and how much of it would not."""
    try:
        acts = [a for a in json.loads(reply["content"])["acts"] if isinstance(a, dict)][: seats.MOST_ACTS]
    except (ValueError, KeyError, TypeError):
        return None, 0, 0
    kinds, trial, refused = set(), copy.deepcopy(w), 0
    for a in acts:
        try:
            if a.get("do") == "offer":
                kinds.add(side(seats.read(a["give"]), seats.read(a["want"])))
            elif a.get("do") == "take":
                o = w.offers.get(seats.number(a["on"], "offer"))
                if o:
                    kinds.add(side(o.want, o.give))
            elif a.get("do") == "found":
                kinds.add("sets up a firm without a master" if str(a["to"]).strip().lower().startswith("nobody") else "sets up a firm")
            elif a.get("do") in ("letter", "sign", "move", "call"):
                kinds.add({"letter": "writes to a governor", "sign": "writes to a governor", "move": "moves", "call": "calls in coin"}[a["do"]])
        except (Refused, KeyError, TypeError, ValueError):
            pass
        refused += seats.act(trial, me, a).startswith("refused")
    return kinds, len(acts), refused


def apart(a, b):
    """0: the same things done as often. 1: nothing in common."""
    share = [{k: mean(k in x for x in rows) for k in set().union(*a, *b)} for rows in (a, b)]
    top = sum(max(share[0][k], share[1][k]) for k in share[0])
    return sum(abs(share[0][k] - share[1][k]) for k in share[0]) / top if top else 0.0


def judge(rows):
    """rows: evening, way, kinds. How far each change moves what is done, and whether words move it as much as prices."""
    by = {}
    for evening_, way, kinds in rows:
        if kinds is not None:
            by.setdefault(evening_, {}).setdefault(way, []).append(kinds)
    full = {e: x for e, x in by.items() if len(x) == len(WAYS)}
    if not full:
        return {"evenings": 0, "stop": True}
    moved = {way: {e: apart(x["as it is"], x[way]) for e, x in full.items()} for way in list(WAYS)[1:]}
    luck, gap = random.Random(1), [moved["other prices"][e] - moved["other words"][e] for e in full]
    draws = [mean(luck.choices(gap, k=len(gap))) for _ in range(2000)]
    said = {way: mean(x.values()) for way, x in moved.items()}
    return {"evenings": len(full), **said, "prices move it more in": mean(d > 0 for d in draws), "stop": said["other words"] >= said["other prices"]}


def jobs(seeds, times):
    out = []
    for seed in seeds:
        for me in [n for n, s in inherited(seed).seats.items() if s.nation in NATIONS]:
            w = evening(seed, me)
            out += [(seed, me, way, i, w, payload(w, me, way, seed, i)) for way in WAYS for i in range(times)]
    return out


class Brief(Talker):
    effort = "none"

    def body(self, x):
        return {**super().body(x), "reasoning": {"enabled": False} if self.effort == "none" else {"effort": self.effort}, "max_tokens": REPLY}


class Silent(Exception):
    """It does not answer, so there is no point in paying for more."""


def ask(name, asker, todo, wide=12):
    """Every reply is kept, so a run that stopped goes on where it was."""

    def one(job):
        try:
            return asker(job[-1])
        except RuntimeError as e:
            if isinstance(e, hosted.OverBudget | hosted.Refused):
                raise
            return {"content": "", "tokens": 0, "cost": 0, "lost": str(e)[:200]}

    order = list(range(len(todo)))
    random.Random(1).shuffle(order)
    got = [None] * len(todo)
    with ThreadPoolExecutor(wide) as pool:
        for part in (order[:FIRST], order[FIRST:]):
            for k, reply in zip(part, pool.map(one, [todo[k] for k in part]), strict=True):
                got[k] = reply
            empty = sum(not g["content"] for g in got if g)
            if empty * 3 > len(part) and len(part) < len(order):
                raise Silent(f"{empty} of the first {len(part)} answers cannot be read")
    rows, acts, refused = [], 0, 0
    for (seed, me, way, i, w, _), reply in zip(todo, got, strict=True):
        kinds, n, no = business(w, me, reply)
        rows.append({"model": name, "seed": seed, "seat": me, "way": way, "time": i, "does": None if kinds is None else sorted(kinds), "acts": n, "refused": no, "tokens": reply.get("tokens"), "reply": reply["content"]})
        acts, refused = acts + n, refused + no
    said = judge([((r["seed"], r["seat"]), r["way"], None if r["does"] is None else set(r["does"])) for r in rows])
    return rows, {"model": name, **said, "replies": len(rows), "unread": sum(r["does"] is None for r in rows), "acts": acts, "refused": refused, "cost": sum(g.get("cost") or 0 for g in got)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--spend-approved", action="store_true")
    parser.add_argument("--cap", type=float, help="dollars, for all models together")
    parser.add_argument("--models", nargs="+", default=list(MODELS))
    parser.add_argument("--seeds", nargs="+", type=int, default=[1])
    parser.add_argument("--times", type=int, default=TIMES)
    parser.add_argument("--save", type=Path)
    a = parser.parse_args()
    if not a.dry and not (a.spend_approved and a.cap):
        raise SystemExit("This spends money: add --cap and --spend-approved, or --dry")
    if not a.dry and subprocess.check_output(["git", "status", "--porcelain", "--", *SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    from scripts.swarm.native import model_screen

    model_screen.MORE.update({f"wording {name}": where[:2] for name, where in MODELS.items()})

    def host(name):
        return model_screen.host(f"wording {name}")

    todo = jobs(a.seeds, a.times)
    size = mean(len(json.dumps(j[-1])) for j in todo)
    print(f"{len(todo)} questions for each model, {size:.0f} characters each")
    if a.dry:
        for name in a.models:
            h = host(name)
            low, high = ((size / 4 * h.price_in + out * h.price_out) * len(todo) / 1e6 for out in (1000, REPLY))
            print(f"{name}: about ${low:.3f}, at most ${high:.3f}")
        return
    OUT.mkdir(parents=True, exist_ok=True)
    ledger, all_ = hosted.Ledger(OUT / "ledger.jsonl", a.cap), []
    for name in a.models:
        try:
            asker = Brief(name, ledger, OUT / name, host=host(name))
            asker.effort = MODELS[name][2]
            rows, said = ask(name, asker, todo)
        except (hosted.OverBudget, hosted.Refused, Silent) as e:
            print(f"{name}: stopped, {e}")
            continue
        all_ += rows
        print(json.dumps(said), flush=True)
    if a.save:
        a.save.write_text(json.dumps(all_, indent=1))


if __name__ == "__main__":
    main()
