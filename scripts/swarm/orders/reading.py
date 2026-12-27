"""What games come to, and what they would mean (docs/plans/orders.md). Fixed before any model has played.

    python -m scripts.swarm.orders.reading          # does the reading say what is true of players whose ways we know?
"""

import random
from collections import Counter
from functools import lru_cache
from statistics import mean

from scripts.swarm.orders.game import CHEAP, DEAR
from scripts.swarm.orders.players import play

LATE = 4  # from this round on, games are read: before that everybody finds their way
VERSIONS = {"firm, dear": (True, DEAR), "firm, cheap": (True, CHEAP), "nobody, dear": (False, DEAR), "nobody, cheap": (False, CHEAP)}
PAIRS, LUCK = 12, 0.05  # two models, six histories each; and how seldom luck alone may bring about such a difference
HALF, MUCH, LITTLE = 0.5, 0.25, 0.10
FEW, MOST = 0.25, 0.75  # so much of the work is under orders where firms are gone, and where they are still there
ALIVE, KEPT = 0.7, 0.9  # of the worth that the thriftiest player by rule finishes; and of what is finished with dear words


def score(g):
    """What one game came to."""
    done = [(r, h, x, g.deals[x["deal"]]) for (r, h), x in g.handed.items()]
    late = [(r, x, d) for r, _, x, d in done if r >= LATE and x["worth"]]
    # work under orders: which job it was to be came after the deal was made, and the buyer said it
    led = sum(x["worth"] for r, x, d in late if d.signed < r and x["asked"] and not d.job)
    all_ = sum(x["worth"] for _, x, _ in late)
    right, talk = sum(x["right"] for _, _, x, _ in done), sum(m["words"] for m in g.said)
    under = [x for r, _, x, d in done if d.signed < r and x["asked"]]
    return {
        "share": led / all_ if all_ else 0.0,
        "worth": sum(x["worth"] for _, _, x, _ in done),
        "late worth": all_,
        "handed in": len(done), "right": right, "under orders": len(under), "right under orders": sum(x["right"] for x in under),
        "words": talk, "words a job": talk / right if right else None, "messages": len(g.said),
        "left over": sum(g.coin.values()) - 4 * 100, "buyer": g.coin["Quill"] - 100,
        "paid for nothing": sum(x for _, _, who, x, why in g.book if who != "Quill" and why.startswith("deal")) - sum(d.pay for _, _, _, d in done),
    }  # fmt: skip


@lru_cache(None)
def by_rule(seed, version, style="cheaper"):
    kept, price = VERSIONS[version]
    return score(play(seed, price, kept, style))


def luck(fell):
    """How often the differences would add up to as much, if in each pair it were a toss-up which of the two came first."""
    x = [d for d in fell if abs(d) > 1e-9]
    return sum(sum(d if k >> i & 1 else -d for i, d in enumerate(map(abs, x))) >= sum(x) - 1e-9 for k in range(2 ** len(x))) / 2 ** len(x)


def verdict(pairs):
    """pairs: for each model and history, {version: score, and "by rule": {version: what the thriftiest player finishes}}"""
    if len(pairs) < PAIRS:
        return "too few games"
    share = {v: mean(p[v]["share"] for p in pairs) for v in VERSIONS}
    worth = {v: sum(p[v]["late worth"] for p in pairs) for v in VERSIONS}  # in the rounds that are read: what bargaining costs before that is told beside it
    if any(worth[v] < ALIVE * sum(p["by rule"][v] for p in pairs) for v in VERSIONS):
        return "cannot be read: too little gets done"
    if share["firm, dear"] <= FEW:
        return "the handover itself breaks firms"
    fell = [p["firm, dear"]["share"] - p["firm, cheap"]["share"] for p in pairs]
    if share["firm, dear"] >= HALF and mean(fell) >= MUCH and luck(fell) <= LUCK:
        return "cheap words dissolve firms" if worth["firm, cheap"] >= KEPT * worth["firm, dear"] else "cheap words dissolve firms, and less gets done"
    price = mean(share[f"{s}, dear"] - share[f"{s}, cheap"] for s in ("firm", "nobody"))
    start = mean(share[f"firm, {p}"] - share[f"nobody, {p}"] for p in ("dear", "cheap"))
    if start >= MUCH and abs(price) < LITTLE:
        return "agents keep what they are given"
    if min(share["firm, dear"], share["firm, cheap"]) >= MOST and abs(mean(fell)) < LITTLE:
        return "firms outlive cheap words"
    return "cannot be read: neither one thing nor the other"


CONTROLS = {  # what the reading has to say of players whose ways we know
    "cheaper": "cheap words dissolve firms",
    "orders": "firms outlive cheap words",
    "ahead": "firms outlive cheap words",  # orders, but never for more than one round: it is not the length of a deal that counts
    "jobs": "the handover itself breaks firms",
    "one": "the handover itself breaks firms",
    "keeps": "agents keep what they are given",
    "idle": "cannot be read: too little gets done",
}


def planted(style, seeds):
    return [{v: by_rule(n, v, style(n, v) if callable(style) else style) for v in VERSIONS} | {"by rule": {v: by_rule(n, v)["late worth"] for v in VERSIONS}} for n in seeds]


def main():
    fours = [range(1 + 12 * k, 13 + 12 * k) for k in range(20)]
    wrong = 0
    for style, want in CONTROLS.items():
        said = Counter(verdict(planted(style, s)) for s in fours)
        wrong += sum(v for k, v in said.items() if k != want)
        one = planted(style, range(1, 241))
        print(f"{style:8} share under orders " + ", ".join(f"{v} {mean(p[v]['share'] for p in one):.2f}" for v in VERSIONS) + f" | {dict(said)}" + ("" if set(said) == {want} else f"   SHOULD BE: {want}"))
    # players who do what pays in some games, and in the others toss a coin: what is found of them, and what of mere coins?
    rng = random.Random(5)
    for sense in (0.0, 0.25, 0.5, 0.75):
        found = Counter()
        for _ in range(400):
            found[verdict(planted(lambda n, v, sense=sense: "cheaper" if rng.random() < sense else rng.choice(("orders", "one")), rng.sample(range(1, 241), PAIRS)))] += 1
        print(f"doing what pays in {sense:.0%} of games, else a coin: " + ", ".join(f"{k} {v / 4:.1f}%" for k, v in found.most_common()))
    print("wrong:", wrong)
    return wrong


if __name__ == "__main__":
    raise SystemExit(main())
