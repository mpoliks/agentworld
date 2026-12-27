"""Offline strategies, using only the buyer's current jobs and active deals."""

import json
import sys
from itertools import product
from math import sqrt
from pathlib import Path
from statistics import mean, stdev

from scripts.swarm.orders import game as g
from scripts.swarm.orders import players as p

TUNE = range(1120100, 1120140)
TEST = range(1121000, 1121400)


class Select(p.Buyer):
    def __init__(self, world, style, bid, reach, margin):
        super().__init__(world, style, bid)
        self.reach = reach
        self.margin = margin

    def buy(self, ranked):
        w = self.g
        if w.step != "A":
            return super().buy(ranked)
        free = [h for h in g.HELPERS if not w.deal_of(h)]
        kept = len(g.HELPERS) - len(free)
        pay = round(min(g.EFFORT) + g.ELSEWHERE[0] + 4 * w.price * g.HEAD + self.bid, 1)
        out = []
        for j in ranked[kept:2]:
            if not free:
                break
            shift = w.round % len(free)
            to = (free[shift:] + free[:shift])[: self.reach]
            cost = w.price * (1 + len(to)) * (g.HEAD + g.words(j.wish))
            if j.value > pay + cost + self.margin:
                out.append(
                    p.act(
                        "offer",
                        to=" and ".join(to),
                        first=w.round,
                        last=w.round,
                        work=f"job {j.letter}",
                        pay=pay,
                    )
                )
                if self.reach == 1:
                    free.remove(to[0])
        return out


def candidates(keep):
    styles = p.FIRMS if keep else p.SPOT
    for s in styles:
        for b in p.BIDS[:1] if s == "orders" else p.BIDS:
            yield s, b, 0, 0
    for b, r, m in product((0, 3, 4, 6, 7, 10), (1, 2) if keep else (1, 2, 3), (0, 4)):
        yield ("both" if keep else "jobs"), b, r, m


def returns(price, policy, seeds):
    style, bid, reach, margin = policy
    factory = (lambda w: Select(w, style, bid, reach, margin)) if reach else None
    return [
        (p.play(n, price, True, style, buyer=factory, bid=bid).coin[g.BUYER] - g.START) / g.ROUNDS
        for n in seeds
    ]


def summary(values):
    mu = mean(values)
    d = 1.96793 * stdev(values) / sqrt(len(values))
    return {
        "mean": mu,
        "low": mu - d,
        "high": mu + d,
        "positive": sum(v > 1e-9 for v in values),
        "negative": sum(v < -1e-9 for v in values),
    }


def compare(price):
    selected = {}
    for keep in (True, False):
        scores = {c: mean(returns(price, c, TUNE)) for c in candidates(keep)}
        for family in ("upstream", "alternative", "combined"):
            choices = [
                c for c in scores if family == "combined" or bool(c[2]) == (family == "alternative")
            ]
            selected[family, keep] = max(choices, key=scores.get)
    cache = {c: returns(price, c, TEST) for c in set(selected.values())}
    result = {}
    for family in ("upstream", "alternative", "combined"):
        f, s = (selected[family, k] for k in (True, False))
        x, y = cache[f], cache[s]
        diff = [a - b for a, b in zip(x, y, strict=True)]
        # Incumbent earns the starting wage for 8 rounds if retained, one if ended.
        result[family] = {
            "retain": f,
            "end": s,
            "retain_mean": mean(x),
            "end_mean": mean(y),
            "gap": summary(diff),
            "fixed_wage": {
                str(w): summary([d + (g.wage(price) - w) * 7 / 8 for d in diff])
                for w in (14.4, 17.3)
            },
        }
    return result


if __name__ == "__main__":
    with Path(sys.argv[1]).open("x") as stream:
        json.dump({str(price): compare(price) for price in (g.DEAR, g.CHEAP)}, stream, indent=2)
        stream.write("\n")
