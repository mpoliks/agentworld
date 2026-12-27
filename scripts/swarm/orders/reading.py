"""What games come to, and what they would mean (docs/plans/orders.md).

    python -m scripts.swarm.orders.reading          # does the reading say what is true of players whose ways we know?
"""

import random
from collections import Counter
from functools import lru_cache
from statistics import mean

from scripts.swarm.orders.game import BUYER, CHEAP, DEAR, HELPERS, ROUNDS, START
from scripts.swarm.orders.players import play

LATE = 5  # from this round on, games are read: before that everybody finds their way
VERSIONS = {"firm, dear": (True, DEAR), "firm, cheap": (True, CHEAP), "nobody, dear": (False, DEAR), "nobody, cheap": (False, CHEAP)}
MIDDLE = 0.03  # half of a dear word. Here it is the price of talk inside a firm that decides which way pays (race.py)
WORLDS = {"today": (True, DEAR, DEAR), "easier market": (True, MIDDLE, DEAR), "cheap inside too": (True, MIDDLE, CHEAP), "all cheap": (True, CHEAP, CHEAP)}  # a helper on hand; what a word costs; and what it costs between two who work together
STARTS = {"firm": "What becomes of firms that are there?", "nobody": "Do firms form where there are none?"}
PAIRS, GAPS, LUCK = 12, 2, 0.05  # histories for each model; so many may lack a share; and how seldom luck alone may bring about such a difference
FEW, HALF, MOST, LITTLE = 0.25, 0.5, 0.75, 0.15  # shares of the work: hardly any, half of it, nearly all; and a difference that is none
ALIVE, BEGUN = 0.7, 0.5  # of the worth that the thriftiest player by rule finishes: in the rounds that are read, and in the whole game
SAYS = {
    "never": ("the handover itself ends them", "none form at either price"),
    "gone": ("cheap words end them", "they form only while words are dear"),
    "fewer": ("cheap words make them fewer, and do not end them", "fewer form with cheap words"),
    "stay": ("they last at either price", "they form at either price"),
    "more": ("cheap words make for more of them", "more form with cheap words"),
    "unclear": ("cannot tell", "cannot tell"),
}


def score(g):
    """What one game came to."""
    done = [(r, h, x, g.deals[x["deal"]]) for (r, h), x in g.handed.items()]
    # the paid work of the rounds that are read. Each of it is one of three: the deal named the job; or it left the job to the buyer, and was made in that round, or before it
    late = [{"round": r, "helper": h, "worth": x["worth"], "how": "named" if d.job else "kept on" if d.signed < r else "taken on", "places": len(d.places), "signed": d.signed, "rounds": (d.last or ROUNDS) - d.first + 1} for r, h, x, d in done if r >= LATE and x["worth"]]
    all_ = sum(x["worth"] for x in late)

    def part(which):
        return sum(x["worth"] for x in late if which(x)) / all_ if all_ else None  # with nothing finished there is no share, and that is not a share of nothing

    right, talk = sum(x["right"] for _, _, x, _ in done), sum(m["words"] for m in g.said)
    bids = {h: [(m["about"], m["coin"]) for m in g.said if m["by"] == h and m["what"] == "offer"] for h in HELPERS}
    return {
        "share": part(lambda x: x["how"] == "kept on"),  # done by somebody who was there for whatever comes, before it was known what comes
        "taken on": part(lambda x: x["how"] == "taken on"),
        "named": part(lambda x: x["how"] == "named"),
        "one place": part(lambda x: x["how"] == "kept on" and x["places"] == 1),
        "first deal": part(lambda x: x["signed"] == 0),
        "late work": late,
        "worth": sum(x["worth"] for _, _, x, _ in done),
        "late worth": all_,
        "handed in": len(done), "right": right,
        "words": talk, "words a job": talk / right if right else None, "messages": len(g.said),
        "on hand": mean(sum(any(d.helper == h and not d.job and d.signed < r and d.covers(r) for d in g.deals.values()) for h in HELPERS) for r in range(LATE, ROUNDS + 1)),  # how many work for the buyer
        "words to others": sum(m["words"] for m in g.said if not m["close"]), "spent on words": sum(m["coin"] for m in g.said),
        "left over": sum(g.coin.values()) - 4 * START, "buyer": g.coin[BUYER] - START, "helpers": {h: g.coin[h] - START for h in HELPERS},
        "bids": {h: {"made": len(b), "taken": sum(n in g.deals for n, _ in b), "lost on the others": sum(c for n, c in b if n not in g.deals)} for h, b in bids.items()},
        "paid for nothing": sum(x for _, _, who, x, why in g.book if who != BUYER and why.startswith("deal")) - sum(d.pay for _, _, _, d in done),
    }  # fmt: skip


def setting(version):
    """(whether somebody is on hand, what a word costs, what it costs inside, or None if that has no price of its own)"""
    return (*VERSIONS[version], None) if version in VERSIONS else WORLDS[version]


@lru_cache(None)
def by_rule(seed, version, style="cheaper"):
    kept, price, inside = setting(version)
    return score(play(seed, price, kept, style, inside=inside))


def paired(seed, scores):
    """One history in all its versions, beside what the thriftiest player by rule makes of it."""
    return scores | {"by rule": {v: {k: by_rule(seed, v)[k] for k in ("worth", "late worth")} for v in scores}}


def luck(fell):
    """How often the differences would add up to as much, if in each pair it were a toss-up which of the two came first."""
    x = [d for d in fell if abs(d) > 1e-9]
    return sum(sum(d if k >> i & 1 else -d for i, d in enumerate(map(abs, x))) >= sum(x) - 1e-9 for k in range(2 ** len(x))) / 2 ** len(x)


def alive(pairs, start):
    """What is wrong with the games themselves, or nothing."""
    return fit(pairs, (f"{start}, dear", f"{start}, cheap"))


def fit(pairs, versions):
    for v in versions:
        for k, least in (("late worth", ALIVE), ("worth", BEGUN)):
            if sum(p[v][k] for p in pairs) < least * sum(p["by rule"][v][k] for p in pairs):
                return "cannot be read: too little gets done"
    if sum(any(p[v]["share"] is None for v in versions) for p in pairs) > GAPS:
        return "cannot be read: too many games in which nothing was finished late"
    return ""


def shares(pairs, start, key="share"):
    """(dear, cheap) for each history in which both have a share."""
    return between(pairs, f"{start}, dear", f"{start}, cheap", key)


def between(pairs, a, b, key="share"):
    return [x for p in pairs if None not in (x := (p[a][key], p[b][key]))]


def kind(both, most=LUCK):
    """What becomes of the share from the first of two versions to the second, by the numbers alone. most: how often luck may bring that about."""
    dear, cheap = (mean(x) for x in zip(*both, strict=True))
    fell = [a - b for a, b in both]
    if max(dear, cheap) <= FEW:
        return "never"
    if dear - cheap >= LITTLE and luck(fell) <= most:
        return "gone" if dear >= HALF and cheap <= dear / 2 else "fewer"
    if cheap - dear >= LITTLE and luck([-x for x in fell]) <= most:
        return "more"
    return "stay" if min(dear, cheap) >= MOST and abs(dear - cheap) < LITTLE else "unclear"


def verdict(pairs, start):
    """The answer of one model to one of the two questions. pairs: one for each history, see paired."""
    if len(pairs) < PAIRS:
        return "too few games"
    return alive(pairs, start) or SAYS[kind(shares(pairs, start))][start == "nobody"]


CONTROLS = {  # what the reading has to say of players whose ways we know: of firms that are there, and of firms that could form
    "cheaper": ("gone", "gone"),
    "orders": ("stay", "stay"),
    "ahead": ("stay", "stay"),  # taken on for one round at a time: it is not the length of a deal that counts
    "narrow": ("stay", "stay"),  # three helpers kept on, each for one place
    "jobs": ("never", "never"),
    "one": ("never", "never"),
    "keeps": ("stay", "never"),
    "idle": (None, None),
}


def planted(style, seeds):
    return [paired(n, {v: by_rule(n, v, style(n, v) if callable(style) else style) for v in VERSIONS}) for n in seeds]


def expected(style, start):
    k = CONTROLS[style][start == "nobody"]
    return SAYS[k][start == "nobody"] if k else "cannot be read: too little gets done"


def main():
    wrong = 0
    for style in CONTROLS:
        for start in STARTS:
            said = Counter(verdict(planted(style, range(1 + 12 * k, 13 + 12 * k)), start) for k in range(20))
            wrong += sum(v for k, v in said.items() if k != expected(style, start))
            print(f"{style:8} {start:7} {dict(said)}" + ("" if set(said) == {expected(style, start)} else f"   SHOULD BE: {expected(style, start)}"))
    # players who do what pays in some games, and in the others toss a coin: what is found of them, and what of mere coins?
    rng, way = random.Random(5), {}
    for sense in (0.0, 0.25, 0.5, 0.75):
        found = []
        for _ in range(400):
            pairs = planted(lambda n, v, sense=sense: "cheaper" if rng.random() < sense else rng.choice(("orders", "jobs")), rng.sample(range(1, 241), PAIRS))
            found.append(kind(shares(pairs, "firm")))
        way[sense] = found
        both = Counter(a if a == b else "the models differ" for a, b in zip(found[::2], found[1::2], strict=True))
        print(f"doing what pays in {sense:.0%} of games, else a coin | one model: " + ", ".join(f"{k} {v / 4:.1f}%" for k, v in Counter(found).most_common()) + " | two models: " + ", ".join(f"{k} {v / 2:.1f}%" for k, v in both.most_common()))
    print("wrong:", wrong)
    return wrong


if __name__ == "__main__":
    raise SystemExit(main())
