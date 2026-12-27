"""Model-free examples using synthetic shares and untouched scripted games."""

import json
import sys
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from statistics import mean

from scripts.swarm.orders import game as g
from scripts.swarm.orders import players as p
from scripts.swarm.orders import quiz
from scripts.swarm.orders import reading as r


def check_quiz():
    with redirect_stdout(StringIO()):
        wrong = quiz.tell(
            [
                (m, page, dict.fromkeys(quiz.SAYS, True))
                for m in quiz.MODELS
                for page in ("before", "now")
                for _ in range(10)
            ]
        )
    w = g.Game(1120000, g.DEAR, False)
    wish = w.h.jobs[0]["A"].wish
    for _ in range(2):
        w.offer(g.BUYER, ("Moss",), 1, 1, "A", (), 20, wish)
    return {
        "perfect_both_wrong": wrong,
        "wish_words": g.words(wish),
        "charges": [m["words"] for m in w.said],
    }


def controls():
    seeds = range(1120010, 1120028)
    for k, j in ((18, 9), (8, 0), (4, 0), (18, 18)):
        pairs = []
        for i, n in enumerate(seeds):
            scores = {}
            for v, limit in zip(("firm, dear", "firm, cheap"), (k, j), strict=True):
                style = ("ahead" if j == 18 else "orders") if i < limit else "jobs"
                scores[v] = r.score(p.play(n, r.VERSIONS[v][1], True, style, bid=0))
            pairs.append(r.paired(n, scores))
        both = r.shares(pairs, "firm")
        yield {
            "standing_counts": [k, j],
            "means": [mean(x) for x in zip(*both, strict=True)],
            "first_deal": [
                mean(x) for x in zip(*r.shares(pairs, "firm", "first deal"), strict=True)
            ],
            "gate": r.alive(pairs, "firm"),
            "p": r.luck([a - b for a, b in both]),
            "label": r.verdict(pairs, "firm"),
        }


def report():
    return {
        "quiz": check_quiz(),
        "scripted": list(controls()),
        "synthetic": [
            {"dear": a, "cheap": b, "kind": r.kind([(a, b)] * 18), "difference": a - b}
            for a, b in ((0.95, 0.80), (0.8, 0.95), (0.6, 0.45), (0.45, 0.6))
        ],
    }


if __name__ == "__main__":
    with Path(sys.argv[1]).open("x") as stream:
        json.dump(report(), stream, indent=2)
        stream.write("\n")
