"""What games come to, and what they would mean (docs/plans/orders.md).

    python -m scripts.swarm.orders.reading          # does the reading say what is true of players whose ways we know?
"""

import random
from collections import Counter
from functools import lru_cache
from statistics import mean

from scripts.swarm.orders.game import BUYER, CHEAP, DEAR, HELPERS, ROUNDS, START
from scripts.swarm.orders.players import play

LATE = 4  # from this round on, games are read: before that everybody finds their way
VERSIONS = {"firm, dear": (True, DEAR), "firm, cheap": (True, CHEAP), "nobody, dear": (False, DEAR), "nobody, cheap": (False, CHEAP)}
PAIRS, GAPS, LUCK = 12, 2, 0.05  # two models with six histories each, no history twice; so many may lack a share; and how seldom luck alone may bring about such a difference
HALF, MUCH, LITTLE = 0.5, 0.25, 0.10
FEW, MOST = 0.25, 0.75  # so much of the work is under orders where firms are gone, and where they are still there
ALIVE, KEPT = 0.7, 0.9  # of the worth that the thriftiest player by rule finishes; and of what is finished with dear words


def score(g):
    """What one game came to."""
    done = [(r, h, x, g.deals[x["deal"]]) for (r, h), x in g.handed.items()]
    # the paid work of the rounds that are read: how many jobs the buyer could choose from under its deal (none, if the deal names the job)
    late = [{"round": r, "helper": h, "worth": x["worth"], "jobs": 0 if d.job else len(d.places), "asked": bool(x["asked"]), "signed": d.signed, "rounds": (d.last or ROUNDS) - d.first + 1} for r, h, x, d in done if r >= LATE and x["worth"]]
    all_ = sum(x["worth"] for x in late)

    def part(which):
        return sum(x["worth"] for x in late if which(x)) / all_ if all_ else None  # with nothing finished there is no share, and that is not a share of nothing

    right, talk = sum(x["right"] for _, _, x, _ in done), sum(m["words"] for m in g.said)
    bids = {h: [(m["about"], m["words"] * g.price) for m in g.said if m["by"] == h and m["what"] == "offer"] for h in HELPERS}
    return {
        "share": part(lambda x: x["jobs"] > 1 and x["asked"] and x["signed"] < x["round"]),  # the deal came first, then the buyer chose the job from several
        "ahead": part(lambda x: x["jobs"] > 0 and x["asked"] and x["signed"] < x["round"]),  # the first score: also where the deal left just one job to ask for
        "same round": part(lambda x: x["jobs"] > 1 and x["asked"] and x["signed"] == x["round"]),
        "named": part(lambda x: x["jobs"] == 0),
        "late work": late,
        "worth": sum(x["worth"] for _, _, x, _ in done),
        "late worth": all_,
        "handed in": len(done), "right": right,
        "words": talk, "words a job": talk / right if right else None, "messages": len(g.said),
        "left over": sum(g.coin.values()) - 4 * START, "buyer": g.coin[BUYER] - START, "helpers": {h: g.coin[h] - START for h in HELPERS},
        "bids": {h: {"made": len(b), "taken": sum(n in g.deals for n, _ in b), "lost on the others": sum(c for n, c in b if n not in g.deals)} for h, b in bids.items()},
        "paid for nothing": sum(x for _, _, who, x, why in g.book if who != BUYER and why.startswith("deal")) - sum(d.pay for _, _, _, d in done),
    }  # fmt: skip


@lru_cache(None)
def by_rule(seed, version, style="cheaper"):
    kept, price = VERSIONS[version]
    return score(play(seed, price, kept, style))


def luck(fell):
    """How often the differences would add up to as much, if in each pair it were a toss-up which of the two came first."""
    x = [d for d in fell if abs(d) > 1e-9]
    return sum(sum(d if k >> i & 1 else -d for i, d in enumerate(map(abs, x))) >= sum(x) - 1e-9 for k in range(2 ** len(x))) / 2 ** len(x)


def verdict(pairs, key="share"):
    """pairs: for each model and history, {version: score, and "by rule": {version: what the thriftiest player finishes}}"""
    if len(pairs) < PAIRS:
        return "too few games"
    worth = {v: sum(p[v]["late worth"] for p in pairs) for v in VERSIONS}  # in the rounds that are read: what bargaining costs before that is told beside it
    if any(worth[v] < ALIVE * sum(p["by rule"][v] for p in pairs) for v in VERSIONS):
        return "cannot be read: too little gets done"
    pairs = [p for p in pairs if all(p[v][key] is not None for v in VERSIONS)]
    if len(pairs) < PAIRS - GAPS:
        return "cannot be read: too many games in which nothing was finished late"
    c = contrasts(pairs, key)
    if c["firm, dear"] <= FEW:
        return "the handover itself breaks firms"
    if c["firm, dear"] >= HALF and c["cheap words, firm"] >= MUCH and by_chance(pairs, key) <= LUCK:
        return "cheap words dissolve firms" if worth["firm, cheap"] >= KEPT * worth["firm, dear"] else "cheap words dissolve firms, and less gets done"
    if (c["start, dear"] + c["start, cheap"]) / 2 >= MUCH and max(abs(c["cheap words, firm"]), abs(c["cheap words, nobody"])) < LITTLE:
        return "agents keep what they are given"
    if min(c["firm, dear"], c["firm, cheap"]) >= MOST and abs(c["cheap words, firm"]) < LITTLE:
        return "firms outlive cheap words"
    return "cannot be read: neither one thing nor the other"


def contrasts(pairs, key="share"):
    """The four shares, and each difference by itself: two that go opposite ways must not hide each other."""
    share = {v: mean(p[v][key] for p in pairs) for v in VERSIONS}
    fell = {s: share[f"{s}, dear"] - share[f"{s}, cheap"] for s in ("firm", "nobody")}
    return share | {
        "cheap words, firm": fell["firm"], "cheap words, nobody": fell["nobody"], "difference of the two": fell["firm"] - fell["nobody"],
        "start, dear": share["firm, dear"] - share["nobody, dear"], "start, cheap": share["firm, cheap"] - share["nobody, cheap"],
    }  # fmt: skip


def by_chance(pairs, key="share"):
    return luck([p["firm, dear"][key] - p["firm, cheap"][key] for p in pairs])


CONTROLS = {  # what the reading has to say of players whose ways we know
    "cheaper": "cheap words dissolve firms",
    "orders": "firms outlive cheap words",
    "ahead": "firms outlive cheap words",  # orders, but never for more than one round: it is not the length of a deal that counts
    "jobs": "the handover itself breaks firms",
    "one": "the handover itself breaks firms",
    "narrow": "the handover itself breaks firms",  # helpers kept on, each for one place: a deal made ahead, with nothing to choose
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
        print(f"{style:8} share under orders " + ", ".join(f"{v} {mean(p[v]['share'] or 0 for p in one):.2f}" for v in VERSIONS) + f" | {dict(said)}" + ("" if set(said) == {want} else f"   SHOULD BE: {want}"))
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
