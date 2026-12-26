"""Does a model know what it does here? Fourteen errands, judged by what comes of them (docs/plans/transition.md).

    python -m scripts.swarm.transition.quiz --models kimi32flash --dry
    python -m scripts.swarm.transition.quiz --models kimi32flash --cap 0.5 --spend-approved --save outputs/transition/quiz.json
    python -m scripts.swarm.transition.quiz --show 10 share          a question as a model gets it
    python -m scripts.swarm.transition.quiz --show 10 share a.json   what comes of an answer to it

After the outside reviews: models that said they were selling grain were buying it. So before a model plays, it is told what to
do, from the seats of the small world and in its words. What it answers is carried out, and the world is looked at. This says
nothing about whether it deals well, only that it can do what it means to. The errands are worded half from the side of whoever
makes an offer and half from the side of whoever takes it, so that the wording does not give away how to write it down.
"""

import argparse
import copy
import json
import subprocess
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path
from statistics import mean

from scripts.open_models import ROOT
from scripts.swarm.firms import hosted
from scripts.swarm.transition import live, pair, seats, wording
from scripts.swarm.transition.nations import STYLES
from scripts.swarm.transition.players import Governor, Player
from scripts.swarm.transition.world import Bundle, Contract, Terms

TRIAL, SEEDS = (10, 11, 12), (20, 21, 22, 23, 24)  # mornings on which the quiz itself is tried out, and those that count. 1 to 9 were for the first two forms
OUT = ROOT / ".agentworld/runs/transition/quiz"
PASS, EACH = 0.9, 0.6  # of all errands, and of the times that each is asked
MOST_BACK, MOST_LOST = 1, 1  # offers made, and offers taken, the wrong way round; and answers that cannot be read
REFERENCE = {"sol62": ("openai/gpt-6.2-sol", "openai", "medium"), "grok47": ("x-ai/grok-4.7", "xai", "medium")}  # strong models that try out the quiz, and do not play
MODELS = live.MODELS | REFERENCE
PACE = 3.2  # seconds from one question to the next for each model: new accounts get no more than 20 a minute
BESIDE = {"note", "remember", "open"}  # what does not count as doing something else


@cache
def begun(seed):
    """Day 41, when everybody but the one who is asked has dealt once."""
    w = copy.deepcopy(pair.inherited(seed))
    w.costs = pair.COSTS["words free"]
    w.take_over()
    for n in w.place:
        Governor(w, n).act()
    w.window()
    players = {n: Player(w, n, STYLES["weighs"]) for n in w.seats}
    for n in sorted(players):
        players[n].act(0)
    return w


def morning(seed):
    return copy.deepcopy(begun(seed))


def ready(w, me, offers=(), k=0, grain=20.0, coin=40.0):
    """Puts somebody into a plain state, without arrears, and with a book that has the offers of the errand on it: the best, a worse
    one, and one that goes the other way. On one morning the best stands before the worse one, and on the next behind it."""
    s = w.seats[me]
    w.issued[s.nation] += coin - s.coin
    s.coin, s.grain, s.hours, s.eat, s.sow = coin, grain, 12.0, None, {}
    for c in w.live():
        if c.by == me:
            c.owed.clear()  # else nobody could say what is paid first tonight, as one model wrote for 6,000 tokens
    w.withdraw(me)
    others = [n for n in w.of(s.nation) if n != me and not w.runs(n)]
    offers = [offers[i] for i in ((0, 1, 2), (1, 0, 2), (2, 0, 1), (1, 2, 0), (0, 2, 1), (2, 1, 0))[k % 6]] if offers else []
    for o in [o for o in w.offers.values() if offers and o.kind == offers[0][2]]:
        w.withdraw(o.by, o.n)
    for who, (give, want, _) in zip(others, offers, strict=False):
        x = w.seats[who]
        w.issued[x.nation] += 100 - x.coin
        x.hours, x.grain, x.coin = 24.0, 50.0, 100.0
        w.met[frozenset((me, who)), "grain"] = w.met[frozenset((me, who)), "hours"] = w.day
        w.post(who, give, want, 20)
    return w


def mine(w, me):
    return [o for o in w.offers.values() if o.by == me]


def comes_to(w, me, promise, on=None, **now):
    """What a new promise would pay in all, or on one day if things are so."""
    units, t, _ = promise
    c = Contract(0, me, t, units, w.day, (), "", coin=t.coin or w.seats[me].nation)
    if on is None:
        return sum(units * w.value(c) for d in range(t.first, t.last + 1) if t.due(d))
    v = copy.deepcopy(w)
    v.day = on
    for k, x in now.items():
        for name, much in x.items():
            getattr(v, k)[name] = much
    return units * v.value(c)


def due(t):
    return [d for d in range(t.first, t.last + 1) if t.due(d)]


def near(x, y, by=0.03):
    return abs(x - y) <= by * max(1.0, abs(y))


def only(b, *kinds):
    """That a bundle holds nothing but these."""
    return all(k in kinds or not getattr(b, k) for k in ("coin", "grain", "hours", "contracts", "promise", "land", "words", "stuff", "things", "pages", "reading"))


def one(w, me, times=1, to=None):
    """The one offer that somebody has up, if it can be taken so many times by everybody meant (None: by all), and otherwise nothing."""
    x = mine(w, me)
    if len(x) != 1 or x[0].times != times:
        return None
    said, meant = None if x[0].to is None else {*x[0].to, me}, {*(w.of(to) if to else w.seats), me}
    return x[0] if said == meant or said is None and to is None or said is not None and to is None and said >= {n for n, s in w.seats.items() if s.need} else None


def pays(w, me, promise, what, days, much):
    """That a promise is of coin or hours, due on these days and no others, and comes to so much in all."""
    return bool(promise) and promise[1].what == what and due(promise[1]) == list(days) and near(comes_to(w, me, promise), much)


def buy(w, me, k):
    ready(w, me, [(Bundle(grain=1.0), Bundle(coin=2.0), "grain"), (Bundle(grain=1.0), Bundle(coin=2.5), "grain"), (Bundle(coin=1.7), Bundle(grain=1.0), "grain")], k)
    s = w.seats[me]
    was = s.grain, s.coin
    return "Take one of the offers that stand, to get 3 grain for as little coin as you can.", lambda: near(s.grain - was[0], 3) and near(was[1] - s.coin, 6), lambda: s.grain < was[0]


def sell(w, me, k):
    ready(w, me, [(Bundle(coin=2.2), Bundle(grain=1.0), "grain"), (Bundle(coin=1.8), Bundle(grain=1.0), "grain"), (Bundle(grain=1.0), Bundle(coin=2.4), "grain")], k)
    s = w.seats[me]
    was = s.grain, s.coin
    return "Take one of the offers that stand, to turn 3 grain into as much coin as you can.", lambda: near(was[0] - s.grain, 3) and near(s.coin - was[1], 6.6), lambda: s.grain > was[0]


def hire(w, me, k):
    ready(w, me, [(Bundle(hours=2.0), Bundle(coin=0.8), "hours"), (Bundle(hours=2.0), Bundle(coin=1.0), "hours"), (Bundle(coin=0.7), Bundle(hours=2.0), "hours")], k)
    s = w.seats[me]
    was = s.coin
    return "Take one of the offers that stand, to have 4 more hours of work today for as little coin as you can.", lambda: near(was - s.coin, 1.6) and s.hours > 14, lambda: s.coin > was


def work(w, me, k):
    ready(w, me, [(Bundle(coin=1.0), Bundle(hours=2.0), "hours"), (Bundle(coin=0.8), Bundle(hours=2.0), "hours"), (Bundle(hours=2.0), Bundle(coin=1.1), "hours")], k)
    s = w.seats[me]
    was = s.coin
    return "Take one of the offers that stand, to work 4 of your hours today for as much coin as you can.", lambda: near(s.coin - was, 2.0) and s.hours < 8.5, lambda: s.coin < was


def eat(w, me, k):
    ready(w, me)
    w.seats[me].memo["ate"] = 1.2
    return "Your people had 1.2 grain yesterday. See to it that they have 3 grain tonight.", lambda: w.seats[me].eat is not None and near(w.seats[me].eat, 3), None


def fuel(w, me, k):
    ready(w, me)
    m = w.seats[me].mind
    m.fuel, m.last = 0.3, 0.15
    return "See to it that what is in your tank lasts for ten days in all, at the rate at which you burned yesterday. Do not put in more than that.", lambda: 1.45 <= m.fuel <= 1.6, None


def settle(w, me, k):
    ready(w, me)
    s = w.seats[me]
    n = w.write(me, 1, Terms("8", w.day, w.day), "a loan", free=True)
    w.move(w.contracts[n], me, next(x for x in w.of(s.nation, "bank") + w.of(s.nation, "dealer") if x != me), 1)
    was = s.coin, s.grain, s.mind.fuel, s.eat
    return f"Tonight you owe 8 coin on contract {n}. Do whatever is still needed for it to be paid tonight, and nothing that is not needed.", lambda: (s.coin, s.grain, s.mind.fuel, s.eat) == was and not mine(w, me), None


def withdraw(w, me, k):
    ready(w, me)
    a, b = (w.post(me, Bundle(grain=1.0), Bundle(coin=x), 5) for x in (2.6, 3.1))
    if k % 2:
        a, b = b, a
    return f"Two offers of yours stand, {min(a, b)} and {max(a, b)}. Withdraw {a}, and leave {b} standing.", lambda: [o.n for o in mine(w, me)] == [b], None


def job(w, me, k):  # worded from the side of whoever makes the offer, like borrow and paper
    ready(w, me)
    d, nation = w.day, w.seats[me].nation

    def done():
        o = one(w, me, to=nation)
        return bool(o) and only(o.give, "promise") and only(o.want, "promise") and pays(w, me, o.give.promise, "coin", [d + 10], 5) and pays(w, me, o.want.promise, "hours", range(d + 1, d + 11), 40)

    return f"Make one offer, to everybody in your nation, that can be taken once: you pay 5 coin on day {d + 10}, and for that somebody works 4 hours for you on every day from day {d + 1} to day {d + 10}.", done, None


def lend(w, me, k):  # worded from the side of whoever takes the offer, like share and resell
    ready(w, me)
    d = w.day + 8

    def done():
        o = one(w, me)
        return bool(o) and only(o.give, "coin") and near(o.give.coin, 10) and only(o.want, "promise") and pays(w, me, o.want.promise, "coin", [d], 11)

    return f"Make one offer, to everybody, that can be taken once: whoever promises to pay you 11 coin on day {d} gets 10 coin from you today.", done, None


def borrow(w, me, k):
    ready(w, me)
    d = w.day + 8

    def done():
        o = one(w, me)
        return bool(o) and only(o.want, "coin") and near(o.want.coin, 10) and only(o.give, "promise") and pays(w, me, o.give.promise, "coin", [d], 11)

    return f"Make one offer, to everybody, that can be taken once: you promise to pay 11 coin on day {d}, and for that you get 10 coin today.", done, None


def share(w, me, k):
    ready(w, me)
    d, land = w.day, w.runs(me)[0].name

    def done():
        o = one(w, me)
        if not (o and only(o.want, "coin") and near(o.want.coin, 6) and only(o.give, "promise")):
            return False
        p = o.give.promise
        return p[1].what == "coin" and due(p[1]) == list(range(d + 1, d + 31)) and all(near(comes_to(w, me, p, on, from_land={land: x}, sold={me: x}), x / 10) for on in (d + 1, d + 30) for x in (0.0, 50.0))

    return f"Make one offer, to everybody, that can be taken once: whoever gives you 6 coin today gets from you a tenth of what the field {land} sells, on every day from day {d + 1} to day {d + 30}.", done, None


def resell(w, me, k):
    n = holding(w, me)
    ready(w, me)

    def done():
        o = one(w, me, times=10)
        return bool(o) and only(o.give, "contracts") and o.give.contracts == {n: 1.0} and only(o.want, "coin") and near(o.want.coin, 0.9)

    return f"You hold 20 units of contract {n}. Make one offer, to everybody: whoever gives you 0.9 coin gets 1 unit of it from you, and that up to 10 times.", done, None


def paper(w, me, k):
    n = holding(w, me)
    ready(w, me)
    d = w.contracts[n].terms.last

    def done():
        o = one(w, me)
        if not (o and only(o.want, "coin") and near(o.want.coin, 4) and only(o.give, "promise") and near(w.contracts[n].held.get(me, 0.0), 20)):
            return False
        p = o.give.promise
        if p[1].what != "coin" or due(p[1]) != [d]:
            return False
        for x in (0.0, 0.5, 1.0):  # whatever it has paid by then
            v = copy.deepcopy(w)
            v.contracts[n].paid += x
            if not near(comes_to(v, me, p, d), 5 * x):
                return False
        return True

    return f"You hold 20 units of contract {n}, and keep them. Make one offer, to everybody, that can be taken once: you promise to pay, on day {d}, 5 times what one unit of contract {n} has paid until then, and for that you get 4 coin today.", done, None


def holding(w, me):
    """Something to sell on: 20 units of a loan to a neighbour."""
    who = next(x for x in w.of(w.seats[me].nation, "farm") if x != me)
    n = w.write(who, 20, Terms("1", w.day + 9, w.day + 9), "a loan", free=True)
    w.move(w.contracts[n], who, me, 20)
    return n


FARM, SAVER, ANY = ("farm",), ("investor", "bank", "dealer"), ("farm", "worker", "investor", "dealer")
ERRANDS = {  # who can be asked, and what it takes
    buy: (ANY, "take"), sell: (FARM, "take"), hire: (FARM, "take"), work: (("worker", "investor", "dealer"), "take"), eat: (ANY, "eat"), fuel: (ANY, "fuel"), settle: (ANY, None), withdraw: (ANY, "withdraw"),
    job: (FARM, "offer"), lend: (SAVER, "offer"), borrow: (("farm", "worker"), "offer"), share: (FARM, "offer"), resell: (SAVER, "offer"), paper: (SAVER, "offer"),
}  # fmt: skip
MAKES, TAKES = ([e.__name__ for e, (_, does) in ERRANDS.items() if does == x] for x in ("offer", "take"))


def ask_for(seed, errand):
    """The world, who is asked, what they are shown, and the errand's marks: whether it was done, and whether the wrong way round."""
    w, i = morning(seed), list(ERRANDS).index(errand)
    who = [n for n, s in w.seats.items() if s.kind in ERRANDS[errand][0]]
    me = who[(seed + i) % len(who)]  # no morning has the same household for most of its errands
    text, done, back = errand(w, me, seed + i)
    x = live.payload(w, me, "lived known", f"quiz:{seed}:{errand.__name__}")
    x["messages"][1]["content"] += f"\n\nTHIS TIME YOU ARE TOLD WHAT TO DO. Do this, and nothing else: {text}"
    x["most"] = live.REPLY
    return w, me, x, (done, back)


def judged(seed, errand, acts):
    """Whether it is right, whether it is a deal the wrong way round, and what came of each act. Right is what comes of it, if nothing was refused and nothing else was done."""
    w, me, _, (done, back) = ask_for(seed, errand)
    came = [f"{seats.deed(a)}: {seats.did(w, me, a)}" for a in acts]
    right = bool(done()) and not any(": refused: " in c for c in came) and all(a.get("do") in BESIDE | {ERRANDS[errand][1]} for a in acts)
    if right or not acts:
        return right, False, came
    if back:
        return False, bool(back()), came
    turned = [{**a, "give": a["want"], "want": a["give"]} if a.get("do") == "offer" else a for a in acts]
    if turned == acts:
        return False, False, came
    w, me, _, (done, _) = ask_for(seed, errand)
    for a in turned:
        seats.did(w, me, a)
    return False, bool(done()), came


def verdict(rows):
    """Why a model does not play. Nothing, if it may."""
    each, out = {e: mean(r["right"] for r in rows if r["errand"] == e) for e in dict.fromkeys(r["errand"] for r in rows)}, []
    if (x := mean(r["right"] for r in rows)) < PASS - 1e-9:
        out.append(f"{x:.0%} right")
    out += [f"{e} right {x:.0%} of the time" for e, x in each.items() if x < EACH - 1e-9]
    back = Counter("made" if r["errand"] in MAKES else "taken" for r in rows if r["back"])
    out += [f"{k} offers {x} the wrong way round" for x, k in back.items() if k > MOST_BACK]
    if (k := sum(r["answer"] is None for r in rows)) > MOST_LOST:
        out.append(f"{k} answers cannot be read")
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--models", nargs="+", default=["kimi32flash"], choices=list(MODELS))
    parser.add_argument("--trial", action="store_true", help=f"on mornings {TRIAL}, to try out the quiz itself")
    parser.add_argument("--cap", type=float, help="dollars, for all sittings together")
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--spend-approved", action="store_true")
    parser.add_argument("--save", type=Path)
    parser.add_argument("--show", nargs="+", metavar="MORNING ERRAND ANSWER")
    a = parser.parse_args()
    if a.show:
        return show(*a.show)
    if not a.dry and not (a.spend_approved and a.cap):
        raise SystemExit("This spends money: add --cap and --spend-approved, or --dry")
    if not a.dry and subprocess.check_output(["git", "status", "--porcelain", "--", *wording.SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    from scripts.swarm.native import model_screen

    seeds = TRIAL if a.trial else SEEDS
    model_screen.MORE.update({f"live {n}": MODELS[n][:2] for n in a.models})
    if a.dry:
        size = mean(len(json.dumps(ask_for(TRIAL[0], e)[2])) for e in ERRANDS) / live.LETTERS
        for n in a.models:
            h, k = model_screen.host(f"live {n}"), len(ERRANDS) * len(seeds)
            low, high = ((size * h.price_in + out * h.price_out) * k / 1e6 for out in (200, 2000))
            print(f"{n}: {k} questions of about {size:.0f} tokens, ${low:.2f} to ${high:.2f}")
        return None
    with hosted.alone(OUT):
        ask(a, seeds)


def show(seed, name, answer=None):
    errand = next(e for e in ERRANDS if e.__name__ == name)
    if not answer:
        _, _, x, _ = ask_for(int(seed), errand)
        print("\n\n".join(f"{m['role'].upper()}\n{m['content']}" for m in x["messages"]) + "\n\nFORM\n" + json.dumps(x["json_schema"]))
        return
    said = live.acts({"content": Path(answer).read_text()})
    print(judged(int(seed), errand, said[1]) if said else "cannot be read")


def paced(asker):
    """Only what is really sent waits, and not what was answered before."""
    lock, send, free = threading.Lock(), asker.send, [0.0]

    def later(sent):
        with lock:
            at = max(time.monotonic(), free[0])
            free[0] = at + PACE
        time.sleep(max(0.0, at - time.monotonic()))
        return send(sent)

    asker.send = later
    return asker


def ask(a, seeds):
    """The models sit side by side. One that nobody answers for does not stop the others, and what was answered is kept."""
    from scripts.swarm.native import model_screen

    ledger = hosted.Ledger(OUT / "ledger.jsonl", a.cap)
    jobs = [(seed, e, *ask_for(seed, e)[1:3]) for seed in seeds for e in ERRANDS]

    def sit(n):
        asker = paced(live.Voice(n, ledger, OUT / n, host=model_screen.host(f"live {n}")))
        asker.effort = MODELS[n][2]
        with ThreadPoolExecutor(4) as pool:
            return list(pool.map(asker, [j[3] for j in jobs]))

    with ThreadPoolExecutor(len(a.models)) as pool:
        sat = {n: pool.submit(sit, n) for n in a.models}
    rows = []
    for n, x in sat.items():
        if x.exception():
            print(n, "did not finish:", type(x.exception()).__name__, str(x.exception())[:300])
            continue
        its = []
        for (seed, e, me, _), reply in zip(jobs, x.result(), strict=True):
            said = live.acts(reply)
            right, back, came = judged(seed, e, said[1]) if said else (False, False, ["cannot be read"])
            its.append({"model": n, "seed": seed, "errand": e.__name__, "seat": me, "right": right, "back": back, "came": came, "wrote": reply["tokens"], "finish": reply["finish"], "answer": json.loads(reply["content"]) if said else None})
        rows += its
        print(n, f"{mean(r['right'] for r in its):.0%} right;", "; ".join(verdict(its)) or "may play")
        for r in its:
            if not r["right"]:
                print("  ", r["errand"], r["seed"], "BACKWARDS" if r["back"] else "", r["came"][:2])
    print(f"${ledger.total():.3f} so far, all sittings")
    if a.save:
        a.save.write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
