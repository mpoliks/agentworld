"""The free checks, before any model plays (docs/plans/valley.md). Scripts wake up on the morning on which agents will wake up, and play the
days that agents will play. We see whether both questions have something at stake on those days, and whether the measures can be fooled.

    python -m scripts.swarm.valley.check                      # on the 16 valleys on which the ground and the scripts were tuned, a minute on four cores
    python -m scripts.swarm.valley.check --fresh --publish    # on 32 others, which nothing was tuned on: these are the marks that count
    python -m scripts.swarm.valley.check --shake              # the main numbers of the ground, a third up and a third down
"""

import argparse
import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean, stdev

from scripts.swarm.valley import first, game, ground, players, reading
from scripts.swarm.valley.game import NEED, again
from scripts.swarm.valley.players import FARMS, Style

OUT = Path("outputs/valley")
SEEDS, FRESH = range(1, 17), range(133, 165)  # valleys to tune on, and valleys to judge by. 101 to 132 were judged before everybody had something to eat on the first morning
DAYS, SURE = 30, 2.5  # days that agents play, standard errors
A, B = first.BEFORE + 1, first.BEFORE + DAYS
WAYS = [(w, h) for w in ("dear", "cheap") for h in ("keep", "job")]
LENDS, TRICKS = ("none", "lend", "sell", "pool"), ("ring", "swap", "idle")
OTHER = {"keep": "job", "job": "keep"}
PLAIN = [(w, h, lend, "", ()) for w, h in WAYS for lend in LENDS]
ODD = [(w, h, "none", "", (f, OTHER[h])) for w, h in WAYS for f in FARMS]  # one farm hires in another way than the other
EMPTY = [(w, h, "none", x, ()) for w, h in (("dear", "keep"), ("cheap", "job")) for x in TRICKS] + [("cheap", "job", "pool", "ring", ())]
SHOWN = ("life", "worst", "brought a day", "late", "made a day", "talk a day", "work for others a day", "in a firm", "deals a day", "rests on paper", "rests on paper on paper", "lives on paper", "hard day", "tricks")


def own(g, house):
    """What a house makes a day, in grain and in coin at 3 for a grain, before it eats."""
    x = 0.0
    for day, what, a, b, q, why, _ in g.books:
        if A <= day <= B and what in ("grain", "coin") and why not in ("eaten", "rot", "given back"):
            x += (q if what == "grain" else q / 3) * ((b == house) - (a == house))
    return x / DAYS


def lender(g, n, loans):
    return any(g.deals[m].lines[0].who == n for m in loans)


def one(todo):
    seed, (word, hire, lend, trick, odd), shaken = todo
    for name, x in shaken:
        for m in (game, ground, players, first):
            if hasattr(m, name):
                setattr(m, name, x)
    s = first.morning(seed, word)
    s.style = Style(hire, lend, trick, odd)
    for _ in range(DAYS):
        s.day()
    g = s.g
    if shaken or odd:
        return {f: own(g, f) for f in FARMS} | {"brought a day": reading.there(g, A, B)["brought"] / DAYS}
    g.audit()
    assert again(g).books == g.books, "the same acts must come to the same"
    hard = [r["eaten"][n] / r["needs"][n] for r in g.days if r["day"] >= A + 10 for n in g.seats if r["needs"][n] > NEED * g.needing and lender(g, n, s.loans)]
    seen = reading.rests(g, {n for n in s.tricks if n in g.deals}, A, B)
    return reading.report(g, A, B) | {f: own(g, f) for f in FARMS} | {"brought a day": round(reading.there(g, A, B)["brought"] / DAYS, 2), "late": reading.there(g, B - 9, B)["brought"] / 10, "hard day": mean(hard) if hard else None, "tricks": max(map(abs, seen.values()))}


def play(cells, shaken=(), jobs=4):
    todo = [(s, c, shaken) for c in cells for s in SEEDS]
    with ProcessPoolExecutor(jobs) as p:
        done = list(p.map(one, todo, chunksize=2))
    return {c: done[i * len(SEEDS) : (i + 1) * len(SEEDS)] for i, c in enumerate(cells)}


def gap(d):
    """The mean of paired differences, and how many standard errors it is from nothing."""
    d = [x for x in d if x is not None]
    return round(mean(d), 3), round(mean(d) / (stdev(d) / len(d) ** 0.5 or 1e-9), 1)


def more(t, a, b, what):
    return gap([x[what] - y[what] if x[what] is not None and y[what] is not None else None for x, y in zip(t[a], t[b], strict=True)])


def goes_over(t, w):
    """What a farm gains a day by hiring for the day, against keeping people on, while the other farm does what it did."""
    out = []
    for i in range(len(SEEDS)):
        out.append(mean((t[w, h, "none", "", (f, OTHER[h])][i][f] - t[w, h, "none", "", ()][i][f]) * (1 if h == "keep" else -1) for h in OTHER for f in FARMS))
    return gap(out)


def verdicts(t):
    """Whether both questions have something at stake, and whether the measures work. The marks say nothing about agents. The ground and the
    scripts were tuned on SEEDS, so only what is seen on FRESH counts."""
    m = {c: {k: mean([r[k] for r in rows if r.get(k) is not None] or [0]) for k in SHOWN} for c, rows in t.items() if not c[4]}
    dear, cheap = goes_over(t, "dear"), goes_over(t, "cheap")
    lent = {f"{w}, {h}": more(t, (w, h, "lend", "", ()), (w, h, "none", "", ()), "brought a day") for w, h in WAYS}
    sold = gap([mean(x) if (x := [t[w, h, "sell", "", ()][i]["hard day"] - t[w, h, "lend", "", ()][i]["hard day"] for w, h in WAYS if None not in (t[w, h, "sell", "", ()][i]["hard day"], t[w, h, "lend", "", ()][i]["hard day"])]) else None for i in range(len(SEEDS))])
    rich = {h: more(t, ("dear", h, "none", "", ()), ("cheap", h, "none", "", ()), "brought a day") for h in OTHER}
    fooled = {f"{w}, {h}, {x}": more(t, (w, h, l, x, ()), (w, h, l, "", ()), "life") for w, h, l, x, _ in EMPTY}
    return {
        "dear words: a farm that goes over to hiring for the day loses by it": (dear[1] <= -SURE, dear),
        "cheap words: it gains by it": (cheap[1] >= SURE, cheap),
        "work in firms is seen where people are kept on, and hardly where they are hired for the day": (all(m[w, h, l, "", ()]["in a firm"] > 0.9 if h == "keep" else m[w, h, l, "", ()]["in a firm"] < 0.3 for w, h in WAYS for l in LENDS), {f"{w}, {h}": round(m[w, h, "none", "", ()]["in a firm"], 2) for w, h in WAYS}),
        "with the same way of hiring, the price of a word alone makes the valley neither richer nor poorer": (all(abs(x[0]) < 0.05 * m["cheap", h, "none", "", ()]["brought a day"] for h, x in rich.items()), rich),
        "lending brings in more, however people are hired and whatever words cost": (all(x[1] >= SURE for x in lent.values()), lent),
        "on a hard day, a lender who can sell what is still to come lives better": (sold[1] >= SURE, sold),
        "what rests on loans is seen": (all(m[w, h, l, "", ()]["rests on paper"] > 0.03 for w, h in WAYS for l in LENDS[1:]) and all(m[w, h, "none", "", ()]["rests on paper"] == 0 for w, h in WAYS), {f"{w}, {h}": round(m[w, h, "lend", "", ()]["rests on paper"], 3) for w, h in WAYS}),
        "nothing rests on coin that goes round, or on bets that cancel out": (all(m[c]["tricks"] < 0.02 for c in EMPTY), {" ".join(c[:4]): round(m[c]["tricks"], 3) for c in EMPTY}),
        "and they leave nobody better off": (all(x[1] < SURE for x in fooled.values()), fooled),
    }


def shakes():
    """The numbers that we picked and that could decide the answer, a third up and a third down."""
    e, fit = game.EFFORT, ground.FIT
    for name, f in {
        "a dear word": lambda x: [("VERSIONS", first.VERSIONS | {"dear": (game.DEAR * x, False)}), ("DEAR", game.DEAR * x)],
        "how much harder one day is than another": lambda x: [("EFFORT", tuple(e[1] + (v - e[1]) * x for v in e))],
        "how often a ground is quiet": lambda x: [("QUIET", ground.QUIET * x)],
        "what an engine can do": lambda x: [("PULL", ground.PULL / x)],
        "how big an engine is": lambda x: [("FIT", fit | {"engine": fit["engine"] * x}), ("SIZE", fit["engine"] * x)],
        "what a job brings": lambda x: [("GOOD", tuple(v * x for v in ground.GOOD)), ("POOR", tuple(v * x for v in ground.POOR))],
    }.items():
        yield f"{name}, a third less", tuple(f(2 / 3))
        yield f"{name}, a third more", tuple(f(4 / 3))


def shake():
    cells = [c for c in PLAIN if c[2] in ("none", "lend")] + ODD
    out = {}
    for name, x in [("as it is", (("QUIET", ground.QUIET),)), *shakes()]:
        t = play(cells, x)
        out[name] = {"dear: goes over": goes_over(t, "dear"), "cheap: goes over": goes_over(t, "cheap"), "lending": gap([mean(t[w, h, "lend", "", ()][i]["brought a day"] - t[w, h, "none", "", ()][i]["brought a day"] for w, h in WAYS) for i in range(len(SEEDS))])}
        print(f"{name:52}", " | ".join(f"{k} {v[0]:+.2f} ({v[1]:+.1f})" for k, v in out[name].items()), flush=True)
    return out


def main():
    global SEEDS
    a = argparse.ArgumentParser()
    a.add_argument("--publish", action="store_true")
    a.add_argument("--shake", action="store_true")
    a.add_argument("--fresh", action="store_true")
    a = a.parse_args()
    SEEDS = FRESH if a.fresh else SEEDS
    OUT.mkdir(parents=True, exist_ok=True)
    if a.shake:
        out = shake()
        if a.publish:
            (OUT / "shake.json").write_text(json.dumps(out, indent=1))
        return
    t = play([*PLAIN, *ODD, *EMPTY])
    table = [dict(zip(("words", "hire", "lend", "trick"), c[:4], strict=True)) | {k: round(mean(x), 3) if (x := [r[k] for r in rows if r[k] is not None]) else None for k in SHOWN} for c, rows in t.items() if not c[4]]
    for r in table:
        print(r)
    v = verdicts(t)
    for k, (ok, seen) in v.items():
        print("yes" if ok else "NO ", k, re.sub(r"[{}']", "", str(seen)))
    if a.publish:
        ground_ = {k: getattr(m, k) for m, names in ((ground, ("JOBS", "GOOD", "POOR", "FIT", "PULL", "FUEL", "WEAR", "LUMP", "QUIET", "SPELL")), (game, ("DEAR", "CHEAP", "EFFORT", "WILD", "NEED", "HARD", "OFTEN"))) for k in names}
        (OUT / "check.json").write_text(json.dumps({"valleys": [SEEDS[0], SEEDS[-1]], "tuned on": [1, 16], "histories": len(SEEDS), "days before": first.BEFORE, "days": DAYS, "ground": ground_, "table": table, "holds": {k: {"holds": ok, "seen": s} for k, (ok, s) in v.items()}}, indent=1))


if __name__ == "__main__":
    main()
