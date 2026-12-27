"""What became of a history: firms, height, what the paper built, what is new, and how people live (docs/plans/valley.md)."""

import copy
import math
from collections import Counter, defaultdict
from statistics import mean

from scripts.swarm.valley import lines as L
from scripts.swarm.valley.game import JOY, NEED, Valley, carry_on

WORDS = ("offered", "signed", "said", "directed", "read", "ended", "written", "withdrawn")


def later(a):
    return a.first > 0


def matter(a):
    return a.kind in ("thing", "ground") or a.kind == "amount" and a.what != "coin"


def height(g, n, seen=()):
    """0: matter, work and coin that change hands on the day. 1: a promise. One more than what it rests on, if it rests on another."""
    d = g.deals[n]
    rests = {a.n for a in d.lines if a.kind == "gets"} | {x[0] if name == "got" else L.number(x[0]) for a in d.lines for name, x in a.calls if name == "got" or name == "price" and str(x[0]).startswith("deal")}
    for a in d.lines:  # a purse stands on what it is paid by
        for name, x in a.calls:
            if name in ("has", "sold") and x[0] in g.purses:
                rests |= {m for m, e in g.deals.items() if m != n and any(x[0] in h for p, h in e.gets.items() if any(b.to == p and later(b) for b in e.lines))}
    own = 1 if any(later(a) and (a.kind != "work" or a.times() != 1 or a.first > d.born) and a.last != d.born for a in d.lines) else 0
    return max([own, *(1 + max(1, height(g, m, (*seen, n))) for m in rests - {n, *seen} if m in g.deals)])


def firms(g, since=1, until=None):
    """Days of work done for somebody else: whoever gets the work says what, under a deal from before; or the deal names the job; or the rest."""
    c = Counter()
    for e in g.log:
        if e["kind"] == "did" and e["deal"] and e["day"] >= since and (not until or e["day"] <= until):
            c["named" if e["named"] else "kept on" if e["old"] else "taken on"] += 1
    return c


def funded(g, d, a):
    """Coin that buys paper: a new promise, or a place in an old one. Not what is lent back, and not a price for something real."""
    if a.what != "coin" or a.kind != "amount" or later(a):
        return False
    back = [b for b in d.lines if b.who == a.to and b is not a]
    return bool(back) and not any(matter(b) and not later(b) or b.kind == "work" for b in back) and any(b.kind in ("gets", "say") or b.kind == "amount" and later(b) for b in back)


def traced(g, since=1, real=None):
    """Follows all coin from those who earned it. What is spent on making things and on stuff is counted by how many hands it had gone
    through as paper: 0 is one's own, 1 is lent by whoever had saved it, 2 has somebody between them. real: the deals that feel
    the ground. Coin that goes round in others gains no hands by it."""
    pool, out, days = defaultdict(lambda: defaultdict(float)), Counter(), {(e["day"], e["who"]): e for e in g.log if e["kind"] == "did"}
    for day, what, a, b, x, why, n in g.books:
        if what != "coin" or x <= 0:
            continue
        have = sum(pool[a].values())
        mix = {h: v / have for h, v in pool[a].items()} if have > 1e-9 else {0: 1.0}
        for h, v in mix.items():
            pool[a][h] = max(0.0, pool[a][h] - v * x)
        if a.startswith("*") or n is None:
            pool[b][0] += x
            continue
        d = g.deals[n]
        lent = next((l for l in d.lines if l.who == a and funded(g, d, l) and day == d.born), None) if real is None or n in real else None
        for h, v in mix.items():
            pool[b][h + 1 if lent else 0] += v * x
        if lent or day < since:
            continue
        made = any(l.kind == "work" and l.who == b and days.get((day, b), {}).get("work") in ("make", "add", "blend") for l in d.lines)
        if made or any(l.who == b and (l.kind == "thing" or l.kind == "amount" and l.what in g.stuffs) for l in d.lines):
            for h, v in mix.items():
                out[h] += v * x
    return out


def feels(g, step=8, ahead=25):
    """Every few days we let all grounds fail, and play the same acts on. The deals whose later payments then change rest on something;
    a payment that comes whatever happens rests on nothing. Returns both kinds. Deals that owed nothing by then are in neither."""

    def owed(books, a, b):
        c = Counter()
        for day, what, who, _, x, _, n in books:
            if n is not None and a <= day <= b and not who.startswith("*") and any(later(l) and l.kind == "amount" and l.who == who for l in g.deals[n].lines):
                c[n, who, what] += x
        return c

    w, i, real, empty = Valley(*g.began), 0, set(), set()
    for day in range(1 + step // 2, g.day, step):
        i = carry_on(w, g.acts, i, day - 1)
        w.books, w.log, w.acts = [], [], []
        v = copy.deepcopy(w)
        v.ruined = {ground: day for ground in v.grounds}
        carry_on(v, g.acts, i, min(day + ahead, g.day) - 1, ruined=True)
        old = {n for n, d in g.deals.items() if d.born < day}
        was, now = (owed(books, day, day + ahead - 1) for books in (g.books, v.books))
        for n, who, what in was:
            if n in old:
                (real if abs(was[n, who, what] - now[n, who, what]) > 0.05 * was[n, who, what] else empty).add(n)
    return real, empty - real


def life(g, since=1, until=None, who=None):
    """As a daily meal: what somebody would have to eat every day to live as well as they did."""
    out = {}
    for n in who or g.seats:
        some = [math.log(max(0.1, r["eaten"][n]) / NEED) + JOY * math.log(1 + r["comfort"][n]) for r in g.days if r["day"] >= since and (not until or r["day"] <= until)]
        out[n] = NEED * math.exp(mean(some))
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


def report(g, since=1, until=None, felt=None):
    until = until or g.day - 1
    span = until - since + 1
    mine = [n for n, d in g.deals.items() if since <= d.born <= until]
    real, empty = felt or feels(g)
    tall, f, t = Counter(min(4, height(g, n)) for n in mine if n in real), firms(g, since, until), traced(g, since, real)
    paper = [n for n in mine if height(g, n) > 0]
    work, spent = sum(f.values()), sum(t.values())
    moved = Counter()
    for day, what, a, _, x, why, _ in g.books:
        if since <= day <= until:
            moved[why.split()[0] if a == "*ground" else why] += x if what == "grain" or a != "*ground" else 0
    lives = life(g, since, until)
    return {
        "life": round(math.exp(mean(map(math.log, lives.values()))), 2), "worst": round(min(lives.values()), 2), "best": round(max(lives.values()), 2),
        "grain a day": round((moved["job"] + moved["wild"]) / span, 1), "left to live on": round((moved["job"] + moved["wild"] - sum(moved[w] for w in (*WORDS, "effort", "fuel", "carried"))) / span, 1), "talk": round(sum(moved[w] for w in WORDS) / span, 2),
        "work for others a day": round(work / span, 2), **{k: round(f[k] / work, 2) if work else None for k in ("kept on", "named", "taken on")},
        "deals a day": round(len(mine) / span, 1), "height": {k: tall[k] for k in range(1, 5)}, "promises": len(paper), "of them empty": round(sum(n in empty for n in paper) / seen, 2) if (seen := sum(n in empty or n in real for n in paper)) else None, "spent on making": round(spent / span, 1),
        "of it others' coin": round(sum(v for h, v in t.items() if h > 0) / spent, 2) if spent else None, "through two or more": round(sum(v for h, v in t.items() if h > 1) / spent, 2) if spent else None,
        "broken": sum(e["kind"] == "broken" and since <= e["day"] <= until for e in g.log),
    }
