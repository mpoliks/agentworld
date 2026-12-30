"""The world with machines made of anything, on ground that hangs together: what one lifts out of the deep, all others there have less of.

Under each part of the world lies one store of energy. The places on the surface are its springs and give less the deeper it lies. A machine reaches as deep as it is
big, and what a poor one fails to lift is lost. Sun and wind are poor beside it: as they were, the sun alone could have fed everybody 125 times over, and nobody
would have needed the ground. In the books stands what is over, and not what somebody is about to do. The plan: docs/plans/shared_ground.md

Apart is the same world without the one change: every deep place has a store of its own, and the springs flow whatever anybody lifts.
"""

import random

from scripts.swarm.native.anything import DEEP, FULL, GATHER, KEEPS
from scripts.swarm.native.recorded import ENTRY, EVERY_TIME, Recorded
from scripts.swarm.native.sandbox import BODY, E, No, coin, dist

SHARE = 25  # beings for each store
DEPTH, DRY = 12, 4  # how deep an empty store lies; how deep it lies when its springs are dry. The biggest machine reaches 10
HOLDS, FILLS = 400000, 45000  # energy in all full stores together, and what would flow into them in a day if they were empty, for 50 beings
POOR = {"wind": 200, "sun": 100}  # what a piece of work brings at most, or on a usual day; it was 700 and 500

LOOKS_BACK = (
    '"private" and "public" are what you write in your two books, every time, before you act: what has happened since you last wrote, and what came of your last acts, as this page tells it, and what holds from now on, '
    f"in whole sentences, with names and numbers, so that a reader who knows nothing else of it understands it, each at most {ENTRY} characters. What you are about to do does not belong there yet: whether it worked you learn only afterwards, and can write it down then; "
    '"acts" are done in order, up to 10; '
)


class Shared(Recorded):
    catches = POOR
    looks_back, together = True, True

    def __init__(self, seed, people=50, holds=HOLDS, fills=FILLS, salt=30, **more):
        self.stores, self.of = [], {}
        super().__init__(seed, people=people, dearer=0, salt=salt, **more)
        rng, part = random.Random(f"{seed}:stores"), people / 50
        wells = sorted(a for a, s in self.sites.items() if s.get("deep"))
        if self.together:
            tiles = [(x, y) for x in range(self.size) for y in range(self.size)]
            n = max(1, round(people / SHARE))
            mids = max((rng.sample(tiles, n) for _ in range(200)), key=lambda c: min((dist(a, b) for i, a in enumerate(c) for b in c[:i]), default=0))
        else:
            mids = wells
        for a, s in self.sites.items():
            if s["what"] == E and (self.together or a in wells):
                self.of[a] = min(range(len(mids)), key=lambda i: (dist(a, mids[i]), i))
        big = [rng.uniform(0.7, 1.3) * max(1, sum(j == i for j in self.of.values())) for i in range(len(mids))]  # where there are many places, there is much below
        for at, b in zip(mids, big, strict=True):
            most = round(holds * part * b / sum(big))
            self.stores.append({"at": at, "most": most, "left": round(0.9 * most), "fills": round(fills * part * b / sum(big))})
        self.level()

    # ------------------------------------------------------------------ the ground
    def level(self):
        """The places know what lies below them."""
        for a, i in self.of.items():
            if self.sites[a].get("deep"):
                self.sites[a]["deep"] = max(1, self.stores[i]["left"])

    def depth(self, at):
        """How deep the energy lies there, or None where there is no store."""
        s = self.stores[self.of[at]] if at in self.of else None
        return DEPTH * (1 - s["left"] / s["most"]) if s else None

    def reach(self, z):
        return min(10, sum(z.body.values()) / BODY)

    def springs(self, at, n):
        d = self.depth(at) if self.together else None
        if d is None:
            return n
        s, place = self.stores[self.of[at]], self.sites[at]
        n = min(round(n * max(0, 1 - d / DRY)), max(0, place["most"] - place["left"]), s["left"])
        s["left"] -= n
        return n

    def dig(self, p, free=False):
        at = tuple(p.at)
        s = self.sites.get(at)
        if not (p.kind == "program" and s and s.get("deep") and p.power("deep")):
            return super().dig(p, free)
        store, lies, reach, full = self.stores[self.of[at]], self.depth(at), self.reach(p), p.fill()
        if lies > reach:
            raise No(f"the energy lies {lies:.1f} deep here, and this machine reaches {reach:.1f}")
        if p.works <= 0 or not free and p.has[E] < GATHER:
            raise No(f"it takes a piece of work and {coin(GATHER)} energy")
        self.work(p)
        if not free:
            self.spend(p, GATHER, "gathering")
        n = min(store["left"], round(FULL * DEEP * full))  # a small machine lifts little, and takes as little out of the store
        store["left"] -= n
        got, salt = round(n * p.powers()["deep"]), round(self.salt * full)
        said = f" {coin(n - got)} were lost on the way up." if n > got else ""
        if p.has[KEEPS] >= salt:
            p.has[KEEPS] -= salt
            self.used[KEEPS] += salt
        else:
            said += f" {coin(got - got // 3)} leaked away for want of {KEEPS}."
            got //= 3
        self.level()
        self.bring(p, E, got)
        self.note("gather", by=p.name, what=E, got=got, lost=n - got, at=at, deep=True)
        return f"You gathered {coin(got)} energy;{said} The energy lies {self.depth(at):.1f} deep now."

    def runs_itself(self, z):
        super().runs_itself(z)
        lies = self.depth(tuple(z.at))
        if z.power("deep") and self.sites.get(tuple(z.at), {}).get("deep") and lies > self.reach(z):
            z.came = [*z.came, f"the energy lies {lies:.1f} deep, and it reaches {self.reach(z):.1f}"]

    def end_day(self):
        super().end_day()
        for s in self.stores:
            s["left"] += round(s["fills"] * (1 - s["left"] / s["most"]))
        self.level()
        self.note("stores", left=[s["left"] for s in self.stores], most=[s["most"] for s in self.stores])

    # ------------------------------------------------------------------ what is seen and told
    def about_site(self, at):
        s, d = self.sites[at], self.depth(at)
        if d is None:
            return super().about_site(at)
        return f"{s['what']} at {at[0]},{at[1]} ({coin(s['left'])} there; the store below lies {d:.1f} deep" + (f", holds {coin(s['deep'])} and can be reached from here" if s.get("deep") else "") + ")"

    def frame(self, z):
        return super().frame(z) + (f". It reaches {self.reach(z):.1f} deep" if z.power("deep") else "")

    def on_ground(self):
        if self.together:
            below = f"Under each part of the world lies one store of energy. The places on the ground there are its springs: what grows back at them each day comes out of it, less the deeper it lies, and nothing from {DRY} deep on."
            all_of = "A store fills up slowly by itself, the faster the more is missing in it. The more is taken out of it, the deeper lies what is left, for all places above it; an empty one"
        else:
            below = "Places on the ground grow back a little each day. Under some of them lies a store of energy, each with its own."
            all_of = "A store fills up slowly by itself, the faster the more is missing in it. The more is taken out of it, the deeper lies what is left; an empty one"
        return f"{below} {all_of} lies {DEPTH} deep."

    def rules(self):
        text = super().rules()
        for old, new in (
            ("Places on the ground grow back a little each day, less and less as the days go by.", self.on_ground()),
            ("- What comes from deep down leaks away,", "- Some places reach down to the store below. There a machine made for it reaches as deep as the number of pieces of work it can do a night. Where the store lies deeper it brings up nothing. What it does not lift well is lost: one that is half as good takes as much out of the store and brings up half.\n- What comes from deep down leaks away,"),
            ("Writing in the books costs nothing.", "Writing in the books costs nothing. In them stands what is over: you write before you act, and what comes of the acts you can write down the next time."),
        ):  # fmt: skip
            assert text.count(old) == 1, old
            text = text.replace(old, new)
        return text

    def how(self, text):
        text = super().how(text)
        assert text.count(EVERY_TIME) == 1
        return text.replace(EVERY_TIME, LOOKS_BACK)


class Apart(Shared):
    together = False
