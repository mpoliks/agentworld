"""What stuff is, and what comes of working it. A first piece of the deeper physics.

There is no list of recipes and no list of inventions here. Every world draws, from its seed, some raw
materials and one hidden law. The law says what comes of putting stuffs together in some shares at some heat.
It is the same law for raw stuff and for whatever has been made, so anything made can be an ingredient.

Nothing is hidden by lack of an answer: whoever tries, finds out. Nothing is judged by a model.

    python -m scripts.swarm.native.matter          # free: does a tree of skills grow out of this?
"""

import argparse
import json
import math
import random
from pathlib import Path
from statistics import median

# hard: what it can cut, and what can cut it. tough: how little it wears. melts: the heat it stands.
# burns: the heat it gives. carries: how little is lost along it. keeps: how little leaks out of it.
# moves: how much of the energy put in comes out as motion. minds: how much of a text it can follow.
PROPERTIES = ("hard", "tough", "melts", "burns", "carries", "keeps", "moves", "minds")
NATURE = 4  # hidden numbers that say how a stuff takes to another
LAYERS = (0, 22, 36, 50, 64, 78)  # how hard the ground is, layer under layer
RAW = 3  # raw stuffs in each layer
OPEN_FIRE = 18  # the heat anybody can make with nothing
OUT = Path("outputs/native/matter_check.json")


class Stuff:
    def __init__(self, has, nature, made=None, layer=None):
        self.has, self.nature, self.made, self.layer = has, nature, made, layer
        self.depth = 0 if not made else 1 + max(s.depth for s, _ in made["of"])

    def roots(self):
        """The raw stuffs it goes back to."""
        return {self} if not self.made else set().union(*(s.roots() for s, _ in self.made["of"]))


class Matter:
    def __init__(self, seed, raw=RAW):
        r = random.Random(f"matter {seed}")
        self.pull = {p: [[r.gauss(0, 1) for _ in range(NATURE)] for _ in range(NATURE)] for p in PROPERTIES}
        self.turn = [[r.gauss(0, 1) for _ in range(NATURE)] for _ in range(NATURE)]
        self.raw = []
        for layer in range(len(LAYERS)):
            for _ in range(raw):
                top = 24 + 7 * layer
                has = {p: r.uniform(2, top) for p in PROPERTIES}
                has["hard"] = min(has["hard"], LAYERS[min(layer + 1, len(LAYERS) - 1)] - 3)  # nothing lying in a layer opens the next by itself
                self.raw.append(Stuff(has, [r.uniform(-1, 1) for _ in range(NATURE)], layer=layer))

    def work(self, of, heat):
        """What comes of these stuffs, in these shares, at this heat. `of` is [(stuff, share)]."""
        whole = sum(n for _, n in of)
        # what draws two stuffs together is not the same from both sides, so they always meet the same way round, however they were written down
        of = sorted(((s, n / whole) for s, n in of), key=lambda x: x[0].nature)
        has = {p: sum(s.has[p] * n for s, n in of) for p in PROPERTIES}
        for i, (a, n) in enumerate(of):
            for b, m in of[i + 1:]:
                # a pair takes to each other best at one heat, and at one share that need not be half and half
                lean = sum(x * y for x, y in zip(a.nature, b.nature, strict=True))
                best = 0.75 * (a.has["melts"] + b.has["melts"]) / 2 + 8 + 10 * lean
                right = math.exp(-(((heat - best) / 9) ** 2))
                share, peak = n / (n + m), 0.5 + 0.4 * math.tanh(2 * (a.nature[0] - b.nature[0]))
                near = math.exp(-(((share - peak) / 0.16) ** 2)) * (n + m)
                for p in PROPERTIES:
                    w = self.pull[p]
                    g = sum(a.nature[x] * w[x][y] * b.nature[y] for x in range(NATURE) for y in range(NATURE))
                    has[p] += 34 * math.tanh(g) * right * near
        mix = [sum(s.nature[k] * n for s, n in of) for k in range(NATURE)]
        nature = [math.tanh(1.3 * sum(self.turn[k][j] * mix[j] for j in range(NATURE)) + 0.5 * mix[k]) for k in range(NATURE)]
        return Stuff({p: min(100.0, max(0.0, v)) for p, v in has.items()}, nature, {"of": of, "heat": heat})


class Tinkerer:
    """Tries things without a plan. How it picks what to try is all that differs."""

    def __init__(self, matter, way, seed):
        self.m, self.way, self.r = matter, way, random.Random(f"{way} {seed}")
        self.known = [s for s in matter.raw if s.layer == 0]
        self.layer, self.tries, self.reached, self.best = 0, 0, {0: 0}, {}
        for s in self.known:
            self.note(s)

    def note(self, s):
        better = False
        for p in PROPERTIES:
            if p not in self.best or s.has[p] > self.best[p].has[p] + 0.5:
                self.best[p], better = s, True
        return better

    def heat(self):
        """A fire is as hot as what burns in it, and no hotter than what it is held in can stand."""
        return max(OPEN_FIRE, min(self.best["burns"].has["burns"], self.best["melts"].has["melts"]) + OPEN_FIRE)

    def step(self):
        self.tries += 1
        raw = [s for s in self.known if not s.made]
        good = list({id(s): s for s in self.best.values()}.values())
        if self.way == "never builds on what it made":
            of = self.r.sample(raw, min(len(raw), self.r.choice((2, 2, 3))))
        else:
            pool = good + raw + self.known[-6:]
            of = list({id(s): s for s in self.r.choices(pool, k=self.r.choice((2, 2, 3)))}.values())
        shares, heat = [self.r.choice((1, 1, 2, 3, 5, 9)) for _ in of], self.r.uniform(5, self.heat())
        if self.way == "varies what worked" and self.r.random() < 0.5:
            made = [s for s in good if s.made]
            if made:
                s = self.r.choice(made)
                of = [x for x, _ in s.made["of"]]
                shares = [max(0.02, n * math.exp(self.r.gauss(0, 0.35))) for _, n in s.made["of"]]
                heat = min(self.heat(), max(1, s.made["heat"] + self.r.gauss(0, 5)))
        s = self.m.work(list(zip(of, shares, strict=True)), heat)
        if self.note(s) or self.r.random() < 0.05:
            self.known.append(s)
        while self.layer + 1 < len(LAYERS) and self.best["hard"].has["hard"] >= LAYERS[self.layer + 1]:
            self.layer += 1
            self.reached[self.layer] = self.tries
            for x in self.m.raw:
                if x.layer == self.layer:
                    self.known.append(x)
                    self.note(x)


WAYS = ("never builds on what it made", "builds on what it made", "varies what worked")


def life(seed, way, tries, who=0):
    t = Tinkerer(Matter(seed), way, f"{seed} {who}")
    for _ in range(tries):
        t.step()
    b = t.best["hard"]
    return {"seed": seed, "way": way, "who": who, "layer": t.layer, "reached": t.reached, "best": {p: round(s.has[p]) for p, s in t.best.items()},
            "steps_behind_best_tool": b.depth, "raw_in_best_tool": sorted(t.m.raw.index(s) for s in b.roots())}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--worlds", type=int, default=24)
    a.add_argument("--tries", type=int, default=6000)
    a = a.parse_args()
    rows = [life(s, w, a.tries) for w in WAYS for s in range(1, a.worlds + 1)]
    for w in WAYS:
        x = [r for r in rows if r["way"] == w]
        print(f"\n{w}: worlds by deepest layer reached {[sum(r['layer'] == k for r in x) for k in range(len(LAYERS))]}, "
              f"steps behind the best tool {median(r['steps_behind_best_tool'] for r in x)}")
        for k in range(1, len(LAYERS)):
            got = [r["reached"][k] for r in x if k in r["reached"]]
            print(f"  layer {k}: {len(got)} of {len(x)} worlds" + (f", after {min(got)} to {max(got)} tries, median {round(median(got))}" if got else ""))
    # several peoples in one world, who never meet: do they end up with the same tools?
    peoples = [[life(s, WAYS[1], a.tries, who) for who in range(1, 6)] for s in range(1, a.worlds + 1)]
    same, pairs, gap = 0, 0, []
    for x in peoples:
        for i, one in enumerate(x):
            for two in x[i + 1:]:
                pairs += 1
                same += one["raw_in_best_tool"] == two["raw_in_best_tool"]
        gap.append(max(r["layer"] for r in x) - min(r["layer"] for r in x))
    print(f"\nfive peoples in each world: the same raw stuffs behind the best tool in {same} of {pairs} pairs; "
          f"layers between the first and the last people: {[gap.count(k) for k in range(len(LAYERS))]} worlds with 0, 1, 2...")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"tries": a.tries, "worlds": a.worlds, "rows": rows, "peoples": peoples}) + "\n")


if __name__ == "__main__":
    main()
