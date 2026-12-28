"""What became of a history: firms, height, what rests on the paper, what is new, and how people live (docs/plans/valley.md)."""

import math
from collections import Counter, defaultdict
from statistics import mean

from scripts.swarm.valley import lines as L
from scripts.swarm.valley.game import JOY, NEED, again

LOOK, OFTEN = 10, 0.5  # of the last days on which somebody worked for others: how many for the same house make it their house


def later(d, a):
    """Whether a line still had something to give after the day on which the deal was made."""
    return a.last is None or a.last > d.born and a.last >= a.first


def height(g, n, seen=()):
    """0: matter, work and coin that change hands on the day. 1: a promise. One more than what it rests on, if it rests on another."""
    d = g.deals[n]
    rests = {a.n for a in d.lines if a.kind == "gets"} | {x[0] if name == "got" else L.number(x[0]) for a in d.lines for name, x in a.calls if name == "got" or name == "price" and str(x[0]).startswith("deal")}
    purses = {x[0] for a in d.lines for name, x in a.calls if name in ("has", "sold") and x[0] in g.purses} | {a.what for a in d.lines if a.kind == "say"}
    rests |= {m for m, e in g.deals.items() if m != n and any(p in purses and any(b.to == p and later(e, b) for b in e.lines) for p in e.gets)}  # a purse stands on what it is paid by
    own = 1 if any(a.kind == "say" or later(d, a) for a in d.lines) else 0
    return max([own, *(1 + max(1, height(g, m, (*seen, n))) for m in rests - {n, *seen} if m in g.deals)])


def firms(g, since=1, until=None):
    """Days of work done for somebody else, and what each of them was. told: whoever gets the work says on the day what it is, and the
    deal does not name it. bound: under a deal for more than a day. back: for the house for which one has mostly worked of late.
    We call it work in a firm if one is told, and is bound or keeps coming back. So hiring the same people anew every morning is a
    firm, a day's work agreed on the evening before is not, and who works for a purse that nobody else speaks for is nobody's staff."""
    c, past, for_ = Counter(), defaultdict(list), Counter()
    for e in g.log:
        if e["kind"] == "did" and e["deal"] and not e["alone"] and (not until or e["day"] <= until):
            last = past[e["who"]][-LOOK:]
            told, back = not e["named"], len(last) > 2 and last.count(e["whose"]) >= OFTEN * len(last)
            past[e["who"]].append(e["whose"])
            if e["day"] >= since:
                c.update({"days": 1, "in a firm": told and (e["bound"] or back), "told": told, "bound": e["bound"], "back": back})
                for_[e["whose"]] += 1
    c["largest"] = max(for_.values(), default=0)
    return c


def floor(g, k, since=1):
    """All paper from some day on that is at least so high. Work and things that change hands at once are not paper."""
    return {n for n, d in g.deals.items() if d.born >= since and not any(a.kind == "work" for a in d.lines) and height(g, n) >= k}


def there(g, since=1, until=None):
    """What a history comes to: grain and stuff brought in, less what the work took; what was made; and how a typical household lives."""
    c, until = Counter(), until or g.day - 1
    for day, what, a, b, x, why, _ in g.books:
        if since <= day <= until:
            c["brought"] += x if a == "*ground" else 0.0
            c["grain"] += x if a == "*ground" and what == "grain" else 0.0
            c["took"] += x if b in ("*effort", "*fuel", "*road") else 0.0
            c["ate"] += x if b in ("*effort", "*fuel", "*road") and what == "grain" else 0.0
            c["made"] += x if why == "made" else 0.0
    return {"brought": c["brought"] - c["took"], "grain": c["grain"] - c["ate"], "stuff": c["brought"] - c["grain"], "made": c["made"], "life": math.exp(mean(map(math.log, life(g, since, until).values())))}


def rests(g, deals, since=1, until=None):
    """What rests on some deals: the same acts are played again, and these deals never come about. What nobody can do any more is not
    done. Returns the part of what was brought, made and lived on that is then missing. Coin that goes round, or a bet, leaves all as it
    was, however real it looks; a loan that paid for an engine takes the engine with it. Nobody finds another way in such a replay, so
    this says how much stands on the paper, and not how much would be lost without it."""
    if not deals:
        return dict.fromkeys(("brought", "grain", "stuff", "made", "life"), 0.0)
    a, b = there(g, since, until), there(again(g, without=deals), since, until)
    return {k: 1 - b[k] / a[k] if a[k] > 1e-9 else 0.0 for k in a}


def life(g, since=1, until=None, who=None):
    """As a daily meal: what somebody would have to eat every day, with none of them hard, to live as well as they did."""
    out = {}
    for n in who or g.seats:
        some = [math.log(max(0.1, r["eaten"][n]) / r["needs"][n]) + JOY * math.log(1 + r["comfort"][n]) for r in g.days if r["day"] >= since and (not until or r["day"] <= until)]
        out[n] = NEED * g.needing * math.exp(mean(some))
    return out


def new(g, day):
    """Kinds of deal that nobody had made before some day, and by how many different sets of people each was taken up."""
    old, out = set(), defaultdict(set)
    for d in g.deals.values():
        s = L.shape(d.lines)
        if d.born < day:
            old.add(s)
        elif s not in old:
            out[s].add(frozenset(d.parties))
    return {s: len(p) for s, p in out.items() if s not in old}


def report(g, since=1, until=None):
    until = until or g.day - 1
    span, f, all_ = until - since + 1, firms(g, since, until), there(g, since, until)
    lives, mine = life(g, since, until), [n for n, d in g.deals.items() if since <= d.born <= until]
    tall, days = Counter(min(4, height(g, n)) for n in mine), f["days"]
    one, two = rests(g, floor(g, 1, since), since, until), rests(g, floor(g, 2, since), since, until)
    talk = sum(x for day, _, _, b, x, _, _ in g.books if b == "*talk" and since <= day <= until)
    return {
        "life": round(math.exp(mean(map(math.log, lives.values()))), 3), "worst": round(min(lives.values()), 3), "best": round(max(lives.values()), 3),
        "grain a day": round(all_["grain"] / span, 2), "stuff a day": round(all_["stuff"] / span, 2), "made a day": round(all_["made"] / span, 2), "talk a day": round(talk / span, 3),
        "work for others a day": round(days / span, 2), **{k: round(f[k] / days, 3) if days else None for k in ("in a firm", "told", "bound", "back", "largest")},
        "deals a day": round(len(mine) / span, 2), "height": {k: tall[k] for k in range(1, 5)},
        "rests on paper": round(one["grain"], 3), "rests on paper on paper": round(two["grain"], 3), "lives on paper": round(one["life"], 3), "lives on paper on paper": round(two["life"], 3),
        "broken": sum(e["kind"] == "broken" and since <= e["day"] <= until for e in g.log),
    }
