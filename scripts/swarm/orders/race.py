"""Which talk gets cheap: that inside a firm, or that in the market (docs/plans/two_prices.md).

    python -m scripts.swarm.orders.race          # what pays in each world, and does the reading say what is true of players whose ways we know?
"""

import random
from collections import Counter
from multiprocessing import Pool
from statistics import mean

from scripts.swarm.orders import game, players, reading
from scripts.swarm.orders.game import BUYER, CHEAP, DEAR
from scripts.swarm.orders.reading import MIDDLE, PAIRS, WORLDS, between, fit, kind, luck

# (the world in which keeping somebody on pays, the one in which buying job by job does)
QUESTIONS = {
    "inside": ("cheap inside too", "easier market"),  # the main one: only the price of talk between two who work together differs
    "market": ("today", "easier market"),  # only the price of talk between others differs
    "all": ("today", "all cheap"),
}
ASKS = {
    "inside": "Where dealing with others is easier, does cheap talk inside keep firms alive?",
    "market": "Does easier dealing with others end firms, if talk inside stays dear?",
    "all": "Do firms end when all talk is cheap?",
}
MOSTLY = reading.LUCK / len(QUESTIONS)  # three questions to each model: so seldom may luck alone answer any one of them
SAYS = {
    "inside": {"gone": "it decides: with it they last, without it they go", "fewer": "it keeps more of them, and does not decide alone", "stay": "they last without it too", "never": "they are gone with it too", "more": "the other way round: fewer last with it", "unclear": "cannot tell"},
    "market": {"gone": "it ends them", "fewer": "it makes them fewer, and does not end them", "stay": "they last", "never": "there were none to end: the handover itself ends them", "more": "it makes for more of them", "unclear": "cannot tell"},
    "all": {"gone": "yes", "fewer": "they become fewer, and do not end", "stay": "no, they last", "never": "there were none to end: the handover itself ends them", "more": "no, there are more of them", "unclear": "cannot tell"},
}  # fmt: skip


def found(pairs, question):
    return kind(between(pairs, *QUESTIONS[question]), MOSTLY)


def verdict(pairs, question):
    """The answer of one model to one question. pairs: its histories, each in all four worlds, see reading.paired."""
    if len(pairs) < PAIRS:
        return "too few games"
    return fit(pairs, QUESTIONS[question]) or SAYS[question][found(pairs, question)]


# players who go by one idea of what decides, whatever pays: what they do in each world
IDEAS = {
    "what pays here": "cheaper",
    "the market decides": dict(zip(WORLDS, ("orders", "jobs", "jobs", "jobs"), strict=True)),  # any easier market ends firms
    "the inside decides": dict(zip(WORLDS, ("orders", "jobs", "orders", "orders"), strict=True)),  # firms last wherever talk inside is cheap
    "firms last": "orders",
    "firms for one round at a time": "ahead",
    "firms for one place each": "narrow",
    "the handover ends firms": "jobs",
    "one round, one place": "there",
}
MEANS = {
    "what pays here": ("gone", "gone", "gone"),
    "the market decides": ("never", "gone", "gone"),
    "the inside decides": ("gone", "gone", "stay"),
    "firms last": ("stay", "stay", "stay"),
    "firms for one round at a time": ("stay", "stay", "stay"),
    "firms for one place each": ("stay", "stay", "stay"),
    "the handover ends firms": ("never", "never", "never"),
    "one round, one place": ("never", "never", "never"),
}


def style(idea, world):
    way = IDEAS[idea]
    return way if isinstance(way, str) else way[world]


def planted(way, seeds):
    """way(history, world): a style of the buyer."""
    return [reading.paired(n, {w: reading.by_rule(n, w, way(n, w)) for w in WORLDS}) for n in seeds]


def pays(world):
    """What a round leaves for the buyer, who begins with somebody on hand: for the best way of each kind."""
    _, price, inside = WORLDS[world]
    out = {}
    for name, styles in (("keeps one on", players.FIRMS), ("job by job", players.SPOT), ("one place, one round", ("there",)), ("keeps three on", ("narrow",))):
        way = players.best(price, styles, inside=inside)
        out[name] = players.left(price, *way, 0, range(1, 201), kept=True, inside=inside)
    return out


def border(inside):
    """The price of a word to others at which keeping somebody on and buying job by job leave the buyer as much."""
    low, high = CHEAP, DEAR
    for _ in range(5):
        middle = (low + high) / 2
        firm, jobs = (players.left(middle, *players.best(middle, styles, inside=inside), 0, range(1, 201), kept=True, inside=inside) for styles in (players.FIRMS, players.SPOT))
        low, high = (middle, high) if firm < jobs else (low, middle)
    return (low + high) / 2


def tried(idea):
    """What is said of 20 times 12 histories of players who go by this idea."""
    return {q: Counter(found(planted(lambda _, w: style(idea, w), range(1 + PAIRS * k, 1 + PAIRS * (k + 1))), q) for k in range(20)) for q in QUESTIONS}


def tossed(sense):
    """What is said of players who do what pays in so many of the games, and in the others toss a coin."""
    rng, out = random.Random(f"race {sense}"), {q: Counter() for q in QUESTIONS}
    for _ in range(400):
        some = planted(lambda n, w: "cheaper" if rng.random() < sense else rng.choice(("orders", "jobs")), rng.sample(range(1, 241), PAIRS))
        for q in QUESTIONS:
            out[q][found(some, q)] += 1
    return out


def warm(x):
    return x, reading.by_rule(*x)


def tell(some, model):
    """What one model's games say."""
    for q, (a, b) in QUESTIONS.items():
        print(f"\n{ASKS[q]}\n  {model:13} {verdict(some, q)}")
        for key in ("share", "taken on", "named", "on hand"):
            if both := between(some, a, b, key):
                x, y = (mean(z) for z in zip(*both, strict=True))
                print(f"    {key:9} {a}: {x:.2f}, {b}: {y:.2f}, fell by {x - y:+.2f}, by luck {luck([i - j for i, j in both]):.3f}, histories {len(both)} of {len(some)}")
    print("\n  what everybody is left with, on average in a game")
    for w in WORLDS:
        print(f"    {w:17} {BUYER} {mean(p[w]['buyer'] for p in some):+7.1f} | the three helpers together {mean(sum(p[w]['helpers'].values()) for p in some):+7.1f} | spent on words {mean(p[w]['spent on words'] for p in some):6.1f} | words, and those to others {mean(p[w]['words'] for p in some):.0f}, {mean(p[w]['words to others'] for p in some):.0f}")


def main():
    wrong = 0
    with Pool(4) as pool:
        print("what a round leaves for the buyer")
        for w, x in zip(WORLDS, pool.map(pays, WORLDS, chunksize=1), strict=True):
            print(f"  {w:17} " + " | ".join(f"{k} {v:6.2f}" for k, v in x.items()) + f" | keeping one on is ahead of the best other way by {x['keeps one on'] - max(x['job by job'], x['one place, one round']):+.2f}")
        prices = (DEAR, MIDDLE, 0.015, CHEAP)
        for p, x in zip(prices, pool.map(border, prices, chunksize=1), strict=True):
            print(f"  talk inside costs {p}: keeping somebody on pays until a word to others costs less than about {x:.3f}")
        print("what is said of players whose ways we know")
        for idea, x in zip(IDEAS, pool.map(tried, IDEAS, chunksize=1), strict=True):
            for q, should in zip(QUESTIONS, MEANS[idea], strict=True):
                wrong += sum(v for k, v in x[q].items() if k != should)
                print(f"  {idea:30} {q:7} {dict(x[q])}" + ("" if set(x[q]) == {should} else f"   SHOULD BE: {should}"))
        print("and of players who do what pays only in some games")
        senses = (0.0, 0.25, 0.5, 0.75)
        for sense, x in zip(senses, pool.map(tossed, senses, chunksize=1), strict=True):
            for q in QUESTIONS:
                print(f"  {sense:.0%} of games, else a coin | {q:7} " + ", ".join(f"{k} {v / 4:.1f}%" for k, v in x[q].most_common()))
    print("wrong:", wrong)
    return wrong


if __name__ == "__main__":
    assert game.ROUNDS == 8
    raise SystemExit(main())
