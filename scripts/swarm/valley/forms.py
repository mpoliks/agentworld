"""Which institutions there are in a history (docs/plans/valley.md). Agents never see any of these names.

We look at what a deal does and not at what anybody calls it. A deal can be several things at once: a loan can also be a pledge and
a share in what comes. For each kind we ask when it was first there, who took it up, and what would be missing without it.
"""

import re
from collections import Counter, defaultdict

from scripts.swarm.valley import reading

SOON = 2  # days. What comes back within these is a way of paying, and no credit
FLOW = ("brought", "sold", "spent", "got")
KINDS = {
    "people kept on": "somebody works for somebody else for more than a day, and is told on the day what to do",
    "people hired for a job": "a day's work, agreed on by itself",
    "credit": "somebody gives now, and gets something back days later",
    "a part in what comes": "somebody gives something now for a part of what a ground, a house or a deal will bring",
    "a deposit": "somebody gives something now, and can ask for it when they like",
    "cover": "somebody gives again and again, and gets something only if they ask or if something happens",
    "a pledge": "a thing, a ground or a claim goes to somebody if something is not paid",
    "letting": "a ground or a thing is somebody else's until some day",
    "a claim sold": "what somebody gets under a deal goes to somebody else from now on",
    "a claim sold on": "and whoever got it sells it once more",
    "a common purse": "several give to a purse, or to one who pays out to several",
    "a vote": "something is done only if some of them say yes",
}


def spread(d, a):
    """Whether a line is for more than one day, or was until somebody ended the deal."""
    return a.times() != 1 or bool(d.ends and d.over is not None and a.last <= d.over + 1 and a.first > 0 and a.kind == "work" and not a.job)


def back(d, a, b):
    """Whether b is what somebody gets later for a."""
    return b.who == a.to and b.to == a.who and b.kind == "amount" and later(d, b) > later(d, a) + SOON


def later(d, a):
    """The last day on which a line can still give something."""
    return 10**6 if a.last is None else max(d.born, a.last)


def begins(d, a):
    return max(d.born, a.first)


def kinds(g, n):
    """What a deal is, among the things that we have names for. Empty if it is something else."""
    d, out = g.deals[n], set()
    amounts = [a for a in d.lines if a.kind == "amount"]
    calls = {id(a): {name for name, _ in a.calls} for a in d.lines}
    for a in d.lines:
        if a.kind == "work":
            out.add("people kept on" if spread(d, a) and not a.job else "people hired for a job")
        if a.kind in ("ground", "thing") and a.until:
            out.add("letting")
        if a.kind == "gets":
            out.add("a claim sold")
            if any(m < n and any(b.kind == "gets" and (b.n, b.what) == (a.n, a.what) and b.to == a.who for b in g.deals[m].lines) for m in g.deals):
                out.add("a claim sold on")
        if a.kind in ("ground", "thing", "gets") and a.cond and re.search(r"behind|kept|paid|done", a.cond):
            out.add("a pledge")
        if calls[id(a)] & {"says", "most"}:
            out.add("a vote")
    if any(a.kind == "work" for a in d.lines):
        return out
    for a in amounts:
        first = begins(d, a) <= d.born + SOON and not spread(d, a) and not a.cond and not a.asks
        for b in amounts:
            if b.who != a.to or b.to != a.who or b is a:
                continue
            if first and b.asks:
                out.add("a deposit")
            elif first and calls[id(b)] & set(FLOW) and re.search(r"brought|sold|spent|got", b.much) and back(d, a, b):
                out.add("a part in what comes")
            elif first and back(d, a, b):
                out.add("credit")
            if spread(d, a) and not a.asks and not a.cond and (b.asks or b.cond and not re.fullmatch(r"\W*kept\(\d+\)\W*", b.cond)):
                out.add("cover")
    givers = defaultdict(set)
    for a in amounts:
        givers[a.to].add(a.who)
    if any(len(x) > 1 and (to in g.purses or sum(b.who == to for b in amounts) > 1) for to, x in givers.items()):
        out.add("a common purse")
    return out


def purses(g, since):
    """Purses to which more than one has given."""
    who = defaultdict(set)
    for day, _, a, b, x, _, _ in g.books:
        if day >= since and b in g.purses and a in g.seats and x > 0:
            who[b].add(a)
    return {p for p, x in who.items() if len(x) > 1}


def between(g, since):
    """Who takes from some and gives on to others: owes somebody and is owed by somebody else on the same day."""
    owes, owed = defaultdict(list), defaultdict(list)
    for n, d in g.deals.items():
        if d.born >= since and kinds(g, n) & {"credit", "a deposit", "a part in what comes"}:
            for a in d.lines:
                if a.kind == "amount" and later(d, a) > d.born + SOON:
                    owes[a.who].append((d.born, later(d, a), a.to))
                    owed[a.to].append((d.born, later(d, a), a.who))
    return {n for n in owes if any(a < y and x < b and one != other for a, b, one in owes[n] for x, y, other in owed.get(n, ()))}


def forms(g, since=1):
    """For each kind: deals, days on which they were made, how many different sets of people, and what of all that was brought in would be missing without them."""
    some = defaultdict(list)
    for n, d in g.deals.items():
        if d.born >= since:
            for k in kinds(g, n) or {"something else" if any(reading.later(a) for a in d.lines) else "a swap"}:
                some[k].append(n)
    out = {}
    for k in (*KINDS, "something else", "a swap"):
        if ns := some.get(k):
            kept = Counter(bool(g.deals[n].paid) or any(g.deals[n].done.values()) for n in ns)
            out[k] = {"deals": len(ns), "first": min(g.deals[n].born for n in ns), "groups": len({frozenset(g.deals[n].parties) for n in ns}), "people": len({p for n in ns for p in g.deals[n].parties}), "came to something": kept[True]}
            if k not in ("a swap", "people kept on", "people hired for a job"):
                out[k]["rests on it"] = round(reading.rests(g, set(ns), since)["brought"], 3)
    if p := purses(g, since):
        out.setdefault("a common purse", {"deals": 0, "first": None, "groups": len(p), "people": 0, "came to something": len(p)})
    if b := between(g, since):
        out["a go-between"] = {"people": len(b), "who": sorted(b)}
    return out


def there(f, k):
    """Whether an institution is there and not only tried: at least three deals that came to something, among at least three people."""
    x = f.get(k, {})
    return x.get("came to something", 0) >= 3 and x.get("people", 0) >= 3

