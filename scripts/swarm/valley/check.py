"""The free checks, before any model plays (docs/plans/valley.md): scripts live in the valley, and we see whether the ground and the
measures do what the plan says that they must.

    python -m scripts.swarm.valley.check [--publish]
"""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean, stdev

from scripts.swarm.valley import players, reading
from scripts.swarm.valley.game import CHEAP, DEAR, again
from scripts.swarm.valley.ground import FIT, FUEL, JOBS, PULL, WEAR

OUT = Path("outputs/valley")
SEEDS, DAYS, SINCE, SURE = range(1, 17), 90, 31, 2.5  # standard errors
WORDS = {"dear": DEAR, "cheap": CHEAP}
SHOWN = ("life", "worst", "left to live on", "grain a day", "talk", "kept on", "of it others' coin", "through two or more", "tricks seen as empty", "loans seen as empty")


def one(cell):
    seed, word, hire, lend, trick = cell
    s = players.play(seed, WORDS[word], players.Style(hire, lend, trick), DAYS)
    g = s.g
    g.audit()
    assert again(g).books == g.books, "the same acts must come to the same"
    real, empty = reading.feels(g, step=10)

    def share(trick):
        some = [n for n, d in g.deals.items() if (n in real or n in empty) and (n in s.tricks if trick else n not in s.tricks and any(reading.funded(g, d, a) for a in d.lines))]
        return sum(n in empty for n in some) / len(some) if some else None

    return reading.report(g, SINCE, felt=(real, empty)) | {"tricks seen as empty": share(True), "loans seen as empty": share(False)}


def cells():
    plain = [(w, h, lend, "") for w in WORDS for h in ("keep", "job") for lend in ("none", "lend", "pool")]
    return plain + [(w, h, "none", t) for w, h in (("dear", "keep"), ("cheap", "job")) for t in ("ring", "swap", "idle")] + [("cheap", "job", "pool", "ring")]


def table(jobs=4):
    todo = [(s, *c) for c in cells() for s in SEEDS]
    with ProcessPoolExecutor(jobs) as p:
        done = dict(zip(todo, p.map(one, todo), strict=True))
    out = {}
    for c in cells():
        rows = [done[(s, *c)] for s in SEEDS]
        got = {k: [r[k] for r in rows if r[k] is not None] for k in SHOWN}
        out[c] = {k: round(mean(v), 2) if v else None for k, v in got.items()} | {"each": [r["left to live on"] for r in rows]}
    return out


def gap(t, a, b):
    """How much more a leaves to live on than b, on the same mornings, and how sure that is, in standard errors."""
    d = [x - y for x, y in zip(t[a]["each"], t[b]["each"], strict=True)]
    return mean(d), mean(d) / (stdev(d) / len(d) ** 0.5 or 1e-9)


def verdicts(t):
    """Every one must hold. The marks were set while the ground was being tuned: they say that the tools work, and nothing about agents."""

    def more(a, b):
        return gap(t, a, b)[1] >= SURE

    ways = [(w, h) for w in WORDS for h in ("keep", "job")]
    empty = [(w, h, x) for w, h in (("dear", "keep"), ("cheap", "job")) for x in ("ring", "swap", "idle")]
    plain = {(w, h, lend): t[w, h, lend, ""] for w, h, lend, x in t if not x}
    return {
        "keeping people on leaves more when words are dear": more(("dear", "keep", "none", ""), ("dear", "job", "none", "")),
        "hiring by the job leaves more when words are cheap": more(("cheap", "job", "none", ""), ("cheap", "keep", "none", "")),
        "lending leaves more, however people are hired": all(more((w, h, "lend", ""), (w, h, "none", "")) for w, h in ways),
        "firms, and none, can both be seen": all(r["kept on"] > 0.7 if h == "keep" else r["kept on"] < 0.15 for (_, h, _), r in plain.items()),
        "others' coin is seen, and coin that somebody gathered": all(plain[w, h, "pool"]["of it others' coin"] > 0.1 and plain[w, h, "pool"]["through two or more"] > 0.02 for w, h in ways) and all(not plain[w, h, "none"]["of it others' coin"] for w, h in ways),
        "paper that rests on nothing leaves nobody better off": all(gap(t, (w, h, "none", x), (w, h, "none", ""))[1] < SURE for w, h, x in empty),
        "and is seen for what it is": all(t[w, h, "none", x]["tricks seen as empty"] > 0.9 and not t[w, h, "none", x]["through two or more"] for w, h, x in empty),
        "while real loans are not": all(plain[w, h, lend]["loans seen as empty"] < 0.1 for w, h in ways for lend in ("lend", "pool")),
        "a ring adds no hands to real lending": abs(t["cheap", "job", "pool", "ring"]["through two or more"] - plain["cheap", "job", "pool"]["through two or more"]) < 0.05,
    }


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--publish", action="store_true")
    a = a.parse_args()
    t = table()
    for c, r in t.items():
        print(" ".join(x or "-" for x in c), {k: r[k] for k in SHOWN})
    v = verdicts(t)
    for k, ok in v.items():
        print("yes" if ok else "NO ", k)
    if a.publish:
        OUT.mkdir(parents=True, exist_ok=True)
        ground = {"jobs": JOBS, "engine": FIT["engine"], "pull": PULL, "fuel": FUEL, "wear": WEAR, "words": WORDS}
        (OUT / "check.json").write_text(json.dumps({"histories": len(SEEDS), "days": DAYS, "read from day": SINCE, "ground": ground, "table": [{"words": c[0], "hire": c[1], "lend": c[2], "trick": c[3], **r} for c, r in t.items()], "holds": v}, indent=1))


if __name__ == "__main__":
    main()
