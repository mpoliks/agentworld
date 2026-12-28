"""Which institutions there are in a history (docs/plans/valley.md). Agents never see any of these names.

We look at what a deal does and not at what anybody calls it. A deal can be several things at once: a loan can also be a pledge and
a share in what comes. What makes it that thing is always one of its lines, given by somebody to somebody, and it has come to something
only when that line has been carried out: a loan when something came back, and not when it was paid out.
"""

import re
from collections import Counter, defaultdict

from scripts.swarm.valley import reading

SOON = 1  # days. What comes back within these is a way of paying, and no credit
FLOWS = r"\b(?:brought|sold|spent|got|has)\("
KINDS = {
    "people kept on": "somebody works for somebody else for more than a day, and is told on the day what to do",
    "people who keep coming back": "the same, but hired anew each time",
    "people hired for a job": "a day's work that is agreed on by itself",
    "credit": "somebody gives something, and gets something fixed back days later",
    "a part in what comes": "somebody gives something for a part of what a ground, a house, a purse or a deal will bring",
    "a deposit": "somebody gives something, and can have it back when they ask",
    "cover": "somebody gives something, and gets more or other things only if they ask or if something happens",
    "an option": "the same, but who asks then has to give something for it",
    "a pledge": "a thing, a ground, a say or a claim goes to somebody if something is not paid",
    "letting": "a ground or a thing is somebody else's until some day",
    "a claim sold": "what somebody gets under a deal goes to somebody else from now on",
    "a claim sold on": "and whoever got it sells it once more, or sells a claim on it",
    "a common purse": "several give to a purse, or to one who later gives to several",
    "a vote": "something is done only if some of them say yes",
}


def begins(d, a):
    return max(d.born, a.first)


def ends(d, a):
    """The last day on which a line can still give something."""
    return None if a.last is None else max(d.born, a.last)


def never(d, a):
    """Whether a deal was ended before a line of it was due for the first time."""
    return a.last is not None and a.last < a.first


def middle(d, a, far):
    """About when a line gives what it gives. far: a day that is taken for the end of what has no end."""
    return (begins(d, a) + (far if a.last is None else ends(d, a))) / 2


def gives(d, a, b):
    """Whether whoever gets what b gives has given something to whoever gives b, by line a: straight, or through a purse in the same deal."""
    return a.who == b.to and (a.to == b.who or any(c.who == a.to and c.to == b.who and c.kind == "amount" for c in d.lines))


def wage(d, b, far):
    """Whether what b gives is pay for work that goes on at the same time, whatever else is in the deal."""
    return any(c.kind == "work" and gives(d, c, b) and abs(middle(d, c, far) - middle(d, b, far)) <= SOON for c in d.lines)


def own(d, b):
    """Whether all that b waits for is that its giver has enough. That is no event, only care."""
    left = re.sub(rf"has\('{b.who}',\s*'[^']*'\)\s*>=?\s*[\d.]+", "", b.cond)
    return bool(b.cond) and not re.search(r"[a-z]+\(", left)


def kinds(g, n):
    """What a deal is, among the things that we have names for: {kind: the lines that make it so}. Empty if it is something else."""
    d, out = g.deals[n], defaultdict(set)
    far = d.born + 60
    told = defaultdict(set)  # who works for whom on what they say: on which days, as far as it matters whether it is more than one
    for k, a in enumerate(d.lines, 1):
        if a.kind == "work" and not a.job and not never(d, a):
            told[a.who, a.to] |= {begins(d, a), *(["more"] if k in d.long else [])}
    for k, a in enumerate(d.lines, 1):
        if a.kind == "work" and not never(d, a):
            out["people kept on" if not a.job and len(told[a.who, a.to]) > 1 else "people hired for a job"].add(k)
        if a.kind in ("ground", "thing") and a.until:
            out["letting"].add(k)
        if a.kind == "gets":
            out["a claim sold"].add(k)
            before = any(m < n and any(b.kind == "gets" and (b.n, b.what) == (a.n, a.what) and b.to == a.who for b in g.deals[m].lines) for m in g.deals)
            if before or any(b.kind == "gets" and b.to == a.what for b in g.deals[a.n].lines):
                out["a claim sold on"].add(k)
        if a.kind in ("ground", "thing", "gets", "say") and re.search(r"\b(?:behind|kept|paid|done)\(", a.cond):
            out["a pledge"].add(k)
        if any(name in ("says", "most") for name, _ in a.calls):
            out["a vote"].add(k)
    for k, b in enumerate(d.lines, 1):
        if b.kind != "amount":
            continue
        paid = wage(d, b, far)
        for j, a in enumerate(d.lines, 1):
            if a is b or a.kind not in ("amount", "work", "thing", "ground") or a.kind in ("thing", "ground") and a.until or not gives(d, a, b):
                continue
            waits = middle(d, b, far) > middle(d, a, far) + SOON
            if a.kind in ("thing", "ground") and a.cond or a.who == b.who:
                continue
            if re.search(FLOWS, b.much) and (waits or a.kind == "amount" and ends(d, b) != ends(d, a)):
                out["a part in what comes"].add(k)
            elif a.kind == "work":
                if waits and not b.asks and not paid:
                    out["credit"].add(k)
            elif b.asks == b.to and a.what == b.what and re.search(r"\b(?:asked|paid)\(", b.much) and not re.search(rf"\bpaid\({k}\)", a.much):
                out["a deposit"].add(k)
            elif a.asks == a.to and re.search(rf"\bpaid\({j}\)", b.much):
                out["credit"].add(k)  # somebody takes as much as they like when they like, and gives something for what they have taken
            elif b.asks == b.to and a.what == b.what and re.search(rf"\bpaid\({k}\)", a.much):
                continue  # the same, seen from the other line
            elif a.asks or a.cond and not re.fullmatch(r"\W*(?:kept|done)\(\d+\)\W*", a.cond) and not waits:
                continue
            elif b.asks == b.to and ends(d, b) != begins(d, b):
                strike = any(c.who == b.to and c.to == b.who and re.search(rf"\b(?:kept|done|paid)\({k}\)", c.cond + c.much) for c in d.lines)
                out["an option" if strike else "cover"].add(k)
            elif b.cond and not own(d, b) and ends(d, b) != d.born and re.search(r"\b(?:brought|sold|spent|got|has|price|says|most)\(", b.cond) and not re.search(r"\bbehind\(", b.cond) and not re.search(FLOWS, b.much):
                out["cover"].add(k)
            elif waits and not paid:
                out["credit"].add(k)
    for k, b in enumerate(d.lines, 1):  # work can pay back too, if nobody pays for it while it goes on
        if b.kind != "work" or never(d, b):
            continue
        with_it = any(c.kind == "amount" and gives(d, b, c) and (abs(middle(d, c, far) - middle(d, b, far)) <= SOON or c.last != c.first and begins(d, c) <= middle(d, b, far) <= (far if c.last is None else c.last)) for c in d.lines)
        if not with_it and any(a.kind == "amount" and gives(d, a, b) and not a.asks and not a.cond and middle(d, b, far) > middle(d, a, far) + SOON for a in d.lines):
            out["credit"].add(k)
    for to in {a.to for a in d.lines}:
        into = [k for k, a in enumerate(d.lines, 1) if a.to == to and a.kind == "amount"]
        from_ = {b.to for b in d.lines if b.who == to and (ends(d, b) is None or ends(d, b) > d.born + SOON)}
        if len({d.lines[k - 1].who for k in into}) > 1 and (to in g.purses or len(from_) > 1):
            out["a common purse"] |= set(into)
    return dict(out)


def real(g, n, kind, ks):
    """Between whom the lines that make a deal what it is have been carried out."""
    d, out = g.deals[n], set()
    if kind == "people kept on":  # agreed on for more days than one, and more than one of them worked
        came = Counter()
        for k in ks:
            came[d.lines[k - 1].who, d.lines[k - 1].to] += d.done[k]
        return {two for two, days in came.items() if days > 1}
    for k in ks:
        a = d.lines[k - 1]
        if d.paid[k] > 0 if a.kind == "amount" else d.done[k]:
            out.add((a.who, a.to))
        elif kind == "a pledge" and any(b.who == a.who and b.to == a.to and d.paid[j] > 0 for j, b in enumerate(d.lines, 1) if j != k):
            out.add((a.who, a.to))  # it was there for something that was paid, so nobody had to take it
    return out


def purses(g, since):
    """Who has given to a purse, for each to which more than one has."""
    who = defaultdict(set)
    for day, _, a, b, x, _, _ in g.books:
        if day >= since and b in g.purses and a in g.seats and x > 0:
            who[b].add(a)
    return {p: x for p, x in who.items() if len(x) > 1}


def between(g, since):
    """Who owes somebody and is owed by somebody else at the same time, and has been paid and has paid: {who: with whom}. A purse can be one."""
    owes, owed = defaultdict(list), defaultdict(list)
    for n, d in g.deals.items():
        if d.born >= since:
            for kind, ks in kinds(g, n).items():
                for k in ks if kind in ("credit", "a deposit", "a part in what comes", "cover") else ():
                    a = d.lines[k - 1]
                    row = d.born, d.over if d.over is not None else ends(d, a) if a.last is not None else 10**6, d.paid[k] > 0
                    owes[a.who].append((*row, a.to))
                    owed[a.to].append((*row, a.who))
    out = {}
    for n in owes:
        if some := {(x, y) for a, b, _, x in owes[n] for c, e, _, y in owed.get(n, ()) if a <= e and c <= b and x != y}:
            paid = {x for _, _, p, x in (*owes[n], *owed[n]) if p}
            out[n] = {x for two in some for x in two} & paid
    return out


def back(g, since):
    """Who works for a house most of the time and is told what to do, though nothing binds them: (who, whose)."""
    past, out = defaultdict(list), defaultdict(int)
    for e in g.log:
        if e["kind"] == "did" and e["deal"] and not e["alone"]:
            last = past[e["who"]][-reading.LOOK :]
            if e["day"] >= since and not e["named"] and not e["bound"] and len(last) > 2 and last.count(e["whose"]) >= reading.OFTEN * len(last):
                out[e["who"], e["whose"]] += 1
            past[e["who"]].append(e["whose"])
    return {x for x, days in out.items() if days > 2}


def forms(g, since=1):
    """For each kind: in how many deals, since when, among how many people, and between how many pairs it came to something; and what of all that was brought in would be missing without it."""
    some = defaultdict(dict)
    for n, d in g.deals.items():
        if d.born >= since:
            for k, ks in (kinds(g, n) or {"something else" if any(reading.later(d, a) for a in d.lines) else "a swap": set(range(1, len(d.lines) + 1))}).items():
                some[k][n] = ks
    out = {}
    for k in (*KINDS, "something else", "a swap"):
        if of := some.get(k):
            pairs = set().union(*(real(g, n, k, ks) for n, ks in of.items()))
            out[k] = {"deals": len(of), "first": min(g.deals[n].born for n in of), "people": len({p for two in pairs for p in two}), "pairs": len(pairs)}
            if k not in ("a swap", "people kept on", "people hired for a job") and any(r["day"] >= since for r in g.days):
                out[k]["rests on it"] = round(reading.rests(g, set(of), since)["grain"], 3)
    if p := purses(g, since):
        pairs = {(a, b) for b, x in p.items() for a in x}
        out["a common purse"] = {"deals": 0, "first": None} | out.get("a common purse", {}) | {"people": len({a for a, _ in pairs}), "pairs": len(pairs)}
    if b := between(g, since):
        out["a go-between"] = {"people": len(set(b) | {x for y in b.values() for x in y}), "pairs": max(map(len, b.values())), "who": sorted(b)}
    if b := back(g, since):
        out["people who keep coming back"] = {"people": len({p for two in b for p in two}), "pairs": len(b)}
    return out


def there(f, k):
    """Whether an institution is there and was not only tried: what makes it one was carried out between at least three pairs, among at
    least three people. So one deal with five who put something in can be enough, and three loans of which nothing came back are not."""
    x = f.get(k, {})
    return x.get("pairs", 0) >= 3 and x.get("people", 0) >= 3
