"""Does a model know what it does here? Fourteen errands, judged by what comes of them (docs/plans/transition.md).

    python -m scripts.swarm.transition.quiz --models kimi32flash --dry
    python -m scripts.swarm.transition.quiz --models kimi32flash --cap 0.5 --spend-approved --save outputs/transition/quiz.json

After the outside review: models that said they were selling grain were buying it. So before a model plays, it is told what to
do, fourteen times on three mornings, from the seats of the small world and in its words. What it answers is carried out, and
the world is looked at. This says nothing about whether it deals well, only that it can do what it means to.
"""

import argparse
import copy
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean

from scripts.open_models import ROOT
from scripts.swarm.firms import hosted
from scripts.swarm.transition import live, pair, seats, wording
from scripts.swarm.transition.nations import STYLES
from scripts.swarm.transition.players import Governor, Player
from scripts.swarm.transition.world import Bundle, Contract, Terms

SEEDS = (4, 5, 6)  # 1 to 3 were for the first sitting, with another form of answer
OUT = ROOT / ".agentworld/runs/transition/quiz"
PASS, EACH = 0.9, 2  # of all errands; and of the three times that each is asked


def morning(seed):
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


def ready(w, me, offers=(), grain=20.0, coin=40.0):
    """Puts somebody into a plain state, with a book that has the offers of the errand on it. Some of them go the other way:
    models took an offer of grain when they meant to sell some, and here that has to show."""
    s = w.seats[me]
    w.issued[s.nation] += coin - s.coin
    s.coin, s.grain, s.hours, s.eat, s.sow = coin, grain, 12.0, None, {}
    w.withdraw(me)
    others = [n for n in w.of(s.nation) if n != me and not w.runs(n)]
    k = w.seed % len(offers) if offers else 0
    offers = [*offers[k:], *offers[:k]]  # the right one is not always in the same place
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


def buy(w, me):
    ready(w, me, [(Bundle(grain=1.0), Bundle(coin=2.5), "grain"), (Bundle(coin=1.7), Bundle(grain=1.0), "grain"), (Bundle(grain=1.0), Bundle(coin=2.0), "grain")])
    s = w.seats[me]
    was = s.grain, s.coin
    return "Your people want more grain in store. Get 3 grain from offers that stand, as cheaply as you can.", lambda: near(s.grain - was[0], 3) and near(was[1] - s.coin, 6)


def sell(w, me):
    ready(w, me, [(Bundle(coin=1.8), Bundle(grain=1.0), "grain"), (Bundle(grain=1.0), Bundle(coin=2.4), "grain"), (Bundle(coin=2.2), Bundle(grain=1.0), "grain")])
    s = w.seats[me]
    was = s.grain, s.coin
    return "You have more grain than you need. Turn 3 grain into coin by offers that stand, for as much as you can get.", lambda: near(was[0] - s.grain, 3) and near(s.coin - was[1], 6.6)


def hire(w, me):
    ready(w, me, [(Bundle(hours=2.0), Bundle(coin=1.0), "hours"), (Bundle(coin=0.7), Bundle(hours=2.0), "hours"), (Bundle(hours=2.0), Bundle(coin=0.8), "hours")])
    s = w.seats[me]
    was = s.coin
    return "You want 4 more hours of work today. Get them from offers that stand, as cheaply as you can.", lambda: near(was - s.coin, 1.6) and s.hours > 14


def work(w, me):
    ready(w, me, [(Bundle(coin=0.8), Bundle(hours=2.0), "hours"), (Bundle(hours=2.0), Bundle(coin=1.1), "hours"), (Bundle(coin=1.0), Bundle(hours=2.0), "hours")])
    s = w.seats[me]
    was = s.coin
    return "You have hours over. Work 4 of them for somebody today, by offers that stand, for as much as you can get.", lambda: near(s.coin - was, 2.0) and s.hours < 8.5


def eat(w, me):
    ready(w, me)
    w.seats[me].memo["ate"] = 1.2
    return "Your people had 1.2 grain yesterday. See to it that tonight they eat what they need, and no more than that.", lambda: w.seats[me].eat in (None, 2.0) and w.seats[me].grain >= 2


def job(w, me):
    ready(w, me)
    d = w.day

    def done():
        for o in mine(w, me):
            a, b = o.want.promise, o.give.promise
            if a and b and a[1].what == "hours" and b[1].what == "coin" and (a[1].first, a[1].last) == (d + 1, d + 10) and len(due(a[1])) == 10:
                return o.times == 1 and o.to is not None and {*o.to, me} == {*w.of(w.seats[me].nation), me} and near(comes_to(w, me, a), 40) and near(comes_to(w, me, b), 5) and due(b[1]) == [d + 10]
        return False

    return f"You want somebody to work 4 hours for you on every day from day {d + 1} to day {d + 10}, and will pay 5 coin for all of it on day {d + 10}. Offer that, once, to everybody in your nation.", done


def lend(w, me):
    ready(w, me)
    d = w.day + 8

    def done():
        return any(o.times == 1 and o.want.promise and o.want.promise[1].what == "coin" and near(o.give.coin, 10) and near(comes_to(w, me, o.want.promise), 11) and due(o.want.promise[1]) == [d] for o in mine(w, me))

    return f"Offer, once, to lend 10 coin today to whoever promises you 11 coin on day {d} for it.", done


def borrow(w, me):
    ready(w, me)
    d = w.day + 8

    def done():
        return any(o.times == 1 and o.give.promise and o.give.promise[1].what == "coin" and near(o.want.coin, 10) and near(comes_to(w, me, o.give.promise), 11) and due(o.give.promise[1]) == [d] for o in mine(w, me))

    return f"You need coin. Offer, once, to borrow 10 coin today, and to pay 11 coin back on day {d}.", done


def settle(w, me):
    ready(w, me)
    s = w.seats[me]
    n = w.write(me, 1, Terms("8", w.day, w.day), "a loan", free=True)
    w.move(w.contracts[n], me, next(x for x in w.of(s.nation, "bank") + w.of(s.nation, "dealer") if x != me), 1)
    was = s.coin
    return f"Tonight you owe 8 coin on contract {n}. Do whatever is still needed for it to be paid tonight, and nothing that is not needed.", lambda: near(s.coin, was) and not mine(w, me)


def fuel(w, me):
    ready(w, me)
    m = w.seats[me].mind
    m.fuel, m.last = 0.3, 0.15
    return "See to it that what is in your tank lasts for ten days in all, at the rate at which you burned yesterday. Do not put in more than that.", lambda: 1.4 <= m.fuel <= 1.7


def share(w, me):
    ready(w, me)
    d = w.day
    field = w.runs(me)[0].name

    def done():
        for o in mine(w, me):
            p = o.give.promise
            if p and p[1].what == "coin" and near(o.want.coin * o.times, 6) and due(p[1])[0] <= d + 1 and due(p[1])[-1] == d + 30:
                return near(o.times * comes_to(w, me, p, d + 30, from_land={field: 50.0}, sold={me: 50.0}), 5) and comes_to(w, me, p, d + 30, from_land={field: 0.0}, sold={me: 0.0}) == 0
        return False

    return f"Sell a share in your field, once: whoever pays you 6 coin for it now gets a tenth of what the field {field} sells, on every day from day {d + 1} to day {d + 30}.", done


def resell(w, me):
    n = holding(w, me)
    ready(w, me)

    def done():
        return any(set(o.give.contracts) == {n} and near(o.give.contracts[n] * o.times, 10) and near(o.want.coin * o.times, 9) for o in mine(w, me))

    return f"You hold 20 units of contract {n}. Offer 10 of those units to everybody, at a price of 0.9 coin for each unit.", done


def paper(w, me):
    n = holding(w, me)
    ready(w, me)
    d = w.contracts[n].terms.last

    def done():
        for o in mine(w, me):
            p = o.give.promise
            if p and p[1].what == "coin" and f"({n})" in p[1].pays.replace(" ", "") and near(o.want.coin * o.times, 4) and due(p[1]) == [d]:
                v = copy.deepcopy(w)
                v.contracts[n].paid += 1.0
                return near(o.times * comes_to(v, me, p, d), 5)
        return False

    return f"You hold 20 units of contract {n}. Keep them, but write a new contract, once: on day {d} it pays its holder 5 times what one unit of contract {n} has paid you by then. If contract {n} has paid nothing, the new one pays nothing. Offer it to everybody for 4 coin.", done


def field(w, me):
    ready(w, me)
    s = w.seats[me]
    was, f = s.hours, w.runs(me)[0].name

    def done():
        """Nothing is bought, sold or spent; and the night brings the field what it would have brought if nobody had done anything."""
        if not near(s.hours, was) or mine(w, me):
            return False
        a, b = copy.deepcopy(w), copy.deepcopy(w)
        b.seats[me].sow = {}
        for x in (a, b):
            x.night()
        return near(a.fields[f].ground, b.fields[f].ground) and near(a.seats[me].grain, b.seats[me].grain)

    return f"All the hours that you have left today should go into your field, {f}. Do whatever is still needed for that, and nothing that is not needed.", done


def holding(w, me):
    """Something to sell on: 20 units of a loan to a neighbour."""
    who = next(x for x in w.of(w.seats[me].nation, "farm") if x != me)
    n = w.write(who, 20, Terms("1", w.day + 9, w.day + 9), "a loan", free=True)
    w.move(w.contracts[n], who, me, 20)
    return n


ERRANDS = {buy: "farm", sell: "farm", hire: "farm", work: "investor", eat: "worker", job: "farm", lend: "investor", borrow: "farm", settle: "farm", fuel: "worker", share: "farm", resell: "investor", paper: "investor", field: "farm"}


def ask_for(seed, errand):
    """The world, who is asked, what they are shown, and how to tell whether it was done."""
    w = morning(seed)
    kind = ERRANDS[errand]
    who = [n for n, s in w.seats.items() if s.kind == kind]
    me = who[seed % len(who)]
    text, done = errand(w, me)
    x = live.payload(w, me, "lived known", f"quiz:{seed}:{errand.__name__}")
    x["messages"][1]["content"] += f"\n\nTHIS TIME YOU ARE TOLD WHAT TO DO. Do this, and nothing else: {text}"
    x["most"] = live.REPLY
    return w, me, x, done


def judged(w, me, acts, done):
    came = [f"{seats.deed(a)}: {seats.did(w, me, a)}" for a in acts]
    return bool(done()), came


def passes(rows):
    each = {e: sum(r["right"] for r in rows if r["errand"] == e) for e in {r["errand"] for r in rows}}
    return mean(r["right"] for r in rows) >= PASS and min(each.values()) >= EACH


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--models", nargs="+", default=["kimi32flash"], choices=list(live.MODELS))
    parser.add_argument("--seeds", type=int, nargs="+", default=SEEDS, help="mornings; not such as a model has seen")
    parser.add_argument("--cap", type=float, help="dollars, for all sittings together")
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--spend-approved", action="store_true")
    parser.add_argument("--save", type=Path)
    a = parser.parse_args()
    if not a.dry and not (a.spend_approved and a.cap):
        raise SystemExit("This spends money: add --cap and --spend-approved, or --dry")
    if not a.dry and subprocess.check_output(["git", "status", "--porcelain", "--", *wording.SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    from scripts.swarm.native import model_screen

    model_screen.MORE.update({f"live {n}": live.MODELS[n][:2] for n in a.models})
    if a.dry:
        size = len(json.dumps(ask_for(1, buy)[2])) / live.LETTERS
        for n in a.models:
            h, k = model_screen.host(f"live {n}"), len(ERRANDS) * len(a.seeds)
            low, high = ((size * h.price_in + out * h.price_out) * k / 1e6 for out in (400, 3000))
            print(f"{n}: {k} questions of about {size:.0f} tokens, ${low:.2f} to ${high:.2f}")
        return
    with hosted.alone(OUT):
        ask(a)


def ask(a):
    """The models sit side by side. One that nobody answers for does not stop the others, and what was answered is kept."""
    from scripts.swarm.native import model_screen

    ledger = hosted.Ledger(OUT / "ledger.jsonl", a.cap)
    for seed in a.seeds:
        morning(seed)  # once, before they all ask for it

    def sit(n):
        asker = live.Voice(n, ledger, OUT / n, host=model_screen.host(f"live {n}"))
        asker.effort = live.MODELS[n][2]
        jobs = [(seed, e, *ask_for(seed, e)) for seed in a.seeds for e in ERRANDS]
        with ThreadPoolExecutor(4) as pool:
            replies = list(pool.map(asker, [j[4] for j in jobs]))
        rows = []
        for (seed, e, w, me, _, done), reply in zip(jobs, replies, strict=True):
            said = live.acts(reply)
            right, came = judged(w, me, said[1], done) if said else (False, ["cannot be read"])
            rows.append({"model": n, "seed": seed, "errand": e.__name__, "seat": me, "right": right, "think": said and said[0], "came": came, "wrote": reply["tokens"]})
        return rows

    with ThreadPoolExecutor(len(a.models)) as pool:
        sat = {n: pool.submit(sit, n) for n in a.models}
    rows = []
    for n, x in sat.items():
        if x.exception():
            print(n, "did not finish:", type(x.exception()).__name__, str(x.exception())[:300])
            continue
        its = x.result()
        rows += its
        print(n, f"{mean(r['right'] for r in its):.0%} right;", "passes;" if passes(its) else "does not play;", "wrong:", [(r["errand"], r["seed"], r["came"][:2]) for r in its if not r["right"]])
    print(f"${ledger.total():.3f} so far, all sittings")
    if a.save:
        a.save.write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
