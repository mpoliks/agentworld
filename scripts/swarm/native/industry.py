"""Uneven ground with a longer way from the ground to energy: ten kinds of matter, five sources of energy, and machines that can do what their body is made for.

There is no list of machines. A body has powers, and each follows from the share of two kinds of matter in it (POWERS). The beings are told of the
sources, and in words what each takes; the numbers they see on every body that they build or read.

  ground   by hand, or badly by any machine      deep     a hard body over energy that goes deep; it does not grow back
  wind     a broad, light body; some places have more of it, and mills side by side share it
  sun      a clear body that conducts; anywhere, more in the fat times
  coal     burned in a body that stands heat. In the same fire ore turns to iron, and sand to glass

A body that conducts passes energy on over many tiles. Putting a body together is work, at which hands get better like at any other, and there are bodies
that do it. And thinking has a body too: a being's own head gives it one look at the world a day, and every further look is a piece of work of a machine
made for it, at the end of the longest way from the ground. It takes energy, it wears, and somebody has to build it, feed it and keep it up. Bodies of
all kinds rust, so that there is no end to the need for matter.
"""

import math
import random
from collections import Counter

from scripts.swarm.native.regions import KEEPS, Regions
from scripts.swarm.native.sandbox import (
    BODY,
    GATHER,
    HANDS,
    REACH,
    RUB,
    WORKS,
    E,
    No,
    Program,
    coin,
    dist,
    units,
)

RAWS = ("stone", "clay", "fibre", "ore", "coal", "sand", "copper", "salt")
FROM = {"ore": "iron", "sand": "glass"}  # what fire turns them into
POWERS = {  # what a body can do: the shares of matter that it needs for all of it
    "deep": {"iron": 0.4, "stone": 0.2},
    "wind": {"fibre": 0.4, "stone": 0.2},
    "sun": {"glass": 0.35, "copper": 0.2},
    "fire": {"clay": 0.4, "stone": 0.2},
    "wire": {"copper": 0.4, "glass": 0.1},
    "build": {"iron": 0.3, "fibre": 0.2, "copper": 0.1},
    "mind": {"copper": 0.25, "glass": 0.25, "iron": 0.2},
}
CLUMSY = 0.3  # what a machine gets of anything it has no power for
DEEP = 2  # how much more than practised hands a body made for it brings up from deep down
CATCH = {"wind": 500, "sun": 300}  # what a piece of work brings at most, or on a usual day
FEED, HEAT, YIELD = 900, 150, 0.67  # coal, ore or sand for a piece of work; energy from 1.00 of coal; iron or glass from 1.00
LOOK, HEAD, MOST = 30, 1, 4  # energy for a look that a machine gives; looks a day from one's own head, and at most
FIT = 1200  # matter that a piece of work fits into a body, for practised hands or a body made for it
RUST = 0.005  # what every body loses each night
WIRE, LOSS = 10, 0.02  # tiles that a full wire reaches beyond the usual; the share lost on each tile


class Works(Program):
    def powers(self):
        whole = sum(self.body.values())
        return {k: math.prod(min(1, self.body[m] / whole / share) for m, share in need.items()) if whole else 0 for k, need in POWERS.items()}

    def strength(self):
        """As in the sandbox, but a body that has lost up to a tenth of a piece's worth is still good for it: rust must not fell it in one night."""
        whole = sum(self.body.values())
        return min(WORKS, (min(whole, 2 * (whole - max(self.body.values(), default=0))) + BODY // 10) // BODY) if whole else 0

    def power(self, kind):
        return self.powers()[kind]


class Industry(Regions):
    recalls, most_looks, more_acts = True, MOST, ("think",)
    matter, with_hands = (*RAWS, *FROM.values()), (*HANDS, "burn", "smelt", "build")
    raws, critical, works = RAWS, ("ore", "coal", "sand", "copper", KEEPS), Works
    head = HEAD
    plain = 4  # so much more of what has no region lies at a place, for whole bodies are built of it
    live = 50  # to be awake for a day; at 100 there was no time for anything but gathering energy: docs/plans/industry.md

    def __init__(self, seed, people=50, matter=0.8, **more):
        super().__init__(seed, people=people, matter=matter, **more)
        rng = random.Random(f"{seed}:ridges")
        self.ridges = [(rng.uniform(0, self.size), rng.uniform(0, self.size), rng.uniform(1.5, 3.5)) for _ in range(max(2, people // 12))]

    # ------------------------------------------------------------------ wind and sun
    def wind(self, at):
        """How windy a place is, from 0.15 to 1. It stays so; the weather changes from day to day."""
        return round(0.15 + 0.85 * max(math.exp(-((at[0] - x) ** 2 + (at[1] - y) ** 2) / 2 / r**2) for x, y, r in self.ridges), 2)

    def weather(self):
        return random.Random(f"{self.seed}:weather:{self.day}").uniform(0.4, 1.4)

    def catch(self, p, what):
        part = p.power(what) if p.kind == "program" else 0
        if not part:
            raise No(f"it takes a body made for {what}")
        if p.works <= 0 or p.has[E] < GATHER:
            raise No(f"it takes a piece of work and {coin(GATHER)} energy")
        near = 1 if what == "wind" else 0
        others = sum(z.power(what) for z in self.programs.values() if z is not p and not z.gone and not z.carrier and dist(z.at, p.at) <= near)
        self.work(p)
        self.spend(p, GATHER, "gathering")
        amount, d = self.help(p, "gather energy")
        self.wear(p, d)
        n = round(CATCH[what] * part * (self.wind(p.at) * self.weather() if what == "wind" else self.season()) * (100 + amount) / 100 / (1 + others))
        self.bring(p, E, n)
        self.note("gather", by=p.name, what=E, got=n, lost=0, at=p.at, source=what)
        return f"You gathered {coin(n)} energy from the {what}."

    # ------------------------------------------------------------------ hands and fire
    def reaches(self, p, s):
        if p.kind == "being":
            return "left", self.hands(p, s["what"])
        deep = p.power("deep") if s.get("deep") else 0
        return ("deep", DEEP * deep) if deep else ("left", CLUMSY)

    def do_gather(self, p, x):
        """A being can put several pieces of work into it at once, with "units"; a machine has its twenty acts."""
        what = str(x.get("what") or "").strip().lower()
        once = lambda: self.catch(p, what) if what in CATCH else super(Industry, self).do_gather(p, x)
        said = [once()]
        try:
            times = min(WORKS, round(float(x.get("units") or 1))) if p.kind == "being" else 1
        except (TypeError, ValueError, OverflowError):
            times = 1
        for _ in range(times - 1):
            try:
                said.append(once())
            except No as e:
                said.append(f"Then no more: {e}.")
                break
        return " ".join(said)

    def fire(self, p):
        part = p.power("fire") if p.kind == "program" else 0
        if not part:
            raise No("it takes a machine with a body that holds a fire")
        if p.works <= 0 or p.has[E] < GATHER:
            raise No(f"it takes a piece of work and {coin(GATHER)} energy")
        return part

    def do_burn(self, p, x):
        part, n = self.fire(p), min(FEED, p.has["coal"])
        if not n:
            raise No("there is no coal in its store")
        self.work(p)
        self.spend(p, GATHER, "fires")
        p.has["coal"] -= n
        self.used["coal"] += n
        got = round(n * HEAT / 100 * part)
        self.bring(p, E, got)
        self.note("burn", by=p.name, coal=n, got=got)
        return f"You burned {coin(n)} coal and got {coin(got)} energy."

    def do_smelt(self, p, x):
        part, what = self.fire(p), str(x.get("what") or "").strip().lower()
        if what not in FROM:
            raise No("fire turns ore to iron, and sand to glass")
        n = min(FEED, p.has[what], 3 * p.has["coal"])
        if n < 3:
            raise No(f"it takes {what}, and a third as much coal, in its store")
        self.work(p)
        self.spend(p, GATHER, "fires")
        for t, k in ((what, n), ("coal", math.ceil(n / 3))):
            p.has[t] -= k
            self.used[t] += k
        got = round(n * YIELD * part)
        self.bring(p, FROM[what], got)
        self.note("smelt", by=p.name, what=what, units=n, got=got)
        return f"You made {coin(got)} {FROM[what]} from {coin(n)} {what}."

    # ------------------------------------------------------------------ putting together, thinking, wear and rust
    def do_build(self, p, x):
        part = self.hands(p, "building") if p.kind == "being" else p.power("build")
        if not part:
            raise No("it takes a body made for building")
        self.machine(p, x["to"])  # it says so if there is none
        what = self.key(x["what"])
        n = min(units(x["units"]), p.has[what])
        if what not in self.matter or not n:
            return super().do_build(p, x)  # it says what is wrong
        if p.works <= 0:
            raise No("fitting matter into a body takes a piece of work, and you have none left today")
        fits, before = max(1, round(FIT * part)), p.works
        n = min(n, fits * p.works)
        p.works -= math.ceil(n / fits)
        if p.kind == "being":
            p.habit = getattr(p, "habit", None) or Counter()
            p.habit["building"] += before - p.works
        said = super().do_build(p, {**x, "units": n / 100})
        return f"You fitted in {coin(n)} {what}, with {before - p.works} pieces of work. {said}"

    def looks(self, p):
        return min(self.most_looks, self.head + int(getattr(p, "lent", 0) + 1e-9))

    def do_think(self, p, x):
        """A being has a machine think for it today; a machine asks a mind."""
        if p.kind == "program":
            if p.power("mind") < 0.5:
                raise No("it takes a body with at least half the power to think")
            return super().do_think(p, x)
        z = self.machine(p, x["to"])
        self.may(p, z)
        part = z.power("mind")
        if not part:
            raise No(f"the body of {z.name} cannot think")
        if z.works <= 0 or z.has[E] < LOOK:
            raise No(f"{z.name} has {z.works} pieces of work left today and holds {coin(z.has[E])} energy; a look takes one piece and {coin(LOOK)}")
        z.works -= 1
        self.spend(z, LOOK, "thinking machines")
        self.rub(z)
        p.lent = getattr(p, "lent", 0) + part
        self.note("lent", by=z.name, to=p.name, part=round(part, 2), maker=z.by)
        return f"{z.name} thinks for you. You have {self.looks(p)} looks today."

    def rub(self, z, n=RUB):
        """Work wears all of a body alike."""
        whole = sum(z.body.values())
        for t, k in list(z.body.items()):
            lost = min(k, math.ceil(n * k / whole)) if whole else 0
            z.body[t] -= lost
            self.used[t] += lost

    def run_programs(self):
        super().run_programs()
        for z in self.programs.values():
            if not z.gone and sum(z.body.values()):
                self.rub(z, sum(z.body.values()) * RUST)

    def end_day(self):
        super().end_day()
        for p in self.living():
            p.lent = 0

    # ------------------------------------------------------------------ wires
    def do_give(self, p, x):
        far = p.power("wire") * WIRE if p.kind == "program" and str(x["what"]).strip().lower() == E and str(x["to"]).strip().lower() != "ground" else 0
        if far:
            z = self.find(p, x["to"], REACH + round(far))
            d = dist(p.at, z.at)
            if d > REACH and z is not p:
                n = min(round(float(x["units"]) * 100), p.has[E])
                if n < 1:
                    raise No("there is no energy to pass on")
                lost = math.ceil(n * min(1, d * LOSS))
                self.spend(p, lost, "lost on the way")
                self.pass_on(p, z, E, n - lost)
                self.note("give", by=p.name, to=z.name, what=E, units=n - lost, lost=lost, text="")
                self.tell(z, f"{p.name} passed {coin(n - lost)} energy on to you.")
                if z.kind == "program":
                    z.mail.append({"from": p.name, "gave": E, "units": (n - lost) / 100, "text": ""})
                return f"You passed {coin(n - lost)} energy on to {z.name}; {coin(lost)} was lost on the way."
        return super().do_give(p, x)

    # ------------------------------------------------------------------ what is seen and told
    def frame(self, z):
        good = [f"{k} {round(100 * v)}%" for k, v in z.powers().items() if v >= 0.005]
        return super().frame(z) + "; its powers: " + (", ".join(good) or "none")

    def sight(self, z):
        return {**super().sight(z), "powers": {k: round(v, 2) for k, v in z.powers().items()}, "wind": self.wind(z.at)}

    def show(self, p, z):
        text = super().show(p, z)
        good = [f"{k} {round(100 * v)}%" for k, v in z.powers().items() if v >= 0.005]
        return text.replace(f"body good for {z.strength()}", f"body good for {z.strength()} ({', '.join(good) or 'no powers'})", 1) if z.strength() else text

    def view(self, name):
        p = self.people[name]
        best = max(((x, y) for x in range(self.size) for y in range(self.size) if dist((x, y), p.at) <= 4), key=lambda t: (self.wind(t), -dist(t, p.at)))
        here = f"Wind here: {self.wind(p.at):.2f} of the most there is" + (f"; in sight it is strongest at {best[0]},{best[1]}, {self.wind(best):.2f}." if self.wind(best) > self.wind(p.at) + 0.05 else ", and nowhere in sight stronger.")
        text = super().view(name).replace("\nPlaces: ", f"\n{here}\nPlaces: ", 1)
        only = f"This is your only look today, unless a machine thinks for you: what you answer now is all you do until tomorrow. Pieces of work that you do not use are lost. You have {p.works}."
        return f"{text}\n\n{only}"

    def facts(self):
        salt, day, _ = super().facts()
        return [
            ("- It comes from places on the ground and from nowhere else, and what is used is gone.", "- There is energy in the ground, which hands can gather, and deep below it, in wind, in the sun and in coal, which only machines can get at. What is used is gone."),
            ("Every place grows back", "Every place on the ground grows back"),
            salt,
            ("They come from places too, and are never used up but by wear.", "Iron and glass are made in fire, from ore and sand; the others come from places too. " + day[1].replace("and are used up only by wear, and", "They are used up by wear, coal by burning, and")),
            ("Each piece of work wears away", self.told() + " Each piece of work wears away"),
            ("A body is built of raw matter, by anybody, bit by bit:", f"A body is built of matter, by anybody, bit by bit: a piece of work fits in up to {coin(FIT)}, for hands practised in building, and a fifth of that for unused ones. Then"),
            ('"think" asks a mind a question in "text",', 'With at least half the power to think, "think" asks a mind a question in "text",'),
            ('"programs" ({"name", "at", "by", "locked"}).'.replace('"programs"', 'here["programs"]'), 'here["programs"] ({"name", "at", "by", "locked"}), here["powers"] (its own), here["wind"] (where it stands, 1 is the most).'),
            ("\n\nFORCE\n", self.thinking() + "\n\nFORCE\n"),
            ("- Under some energy places there is more energy, deep down, that does not grow back. Only a program with a body can gather it.", "- Under some energy places there is more energy, deep down, that does not grow back. What is gathered from the ground or from deep down leaks without salt, for machines as well; what comes from wind, sun and coal does not."),
        ]

    def thinking(self):
        return (
            f"\n\nTHINKING\n- Your own head gives you {HEAD} look at the world a day. Any more, up to {MOST} in all, are thought for you by a machine that can think: the act \"think\", with \"to\" a program within {REACH} tiles that is open to you. "
            f"Each such look takes one of the pieces of work that it did not use in the night, and {coin(LOOK)} energy out of its store. With less than the full power, a piece gives only that part of a look."
        )

    def told(self):
        return (
            "What else a body can do follows from what it is made of, as it would in the real world. Something hard with weight behind it reaches energy deep down. Something broad and light on a heavy foot catches wind. "
            f"Something clear, on something that conducts, catches the sun. Something that stands heat holds a fire. What conducts, and is shielded, passes energy on to whoever is up to {REACH + WIRE} tiles away, and loses a little on every tile. "
            "Something hard and supple that conducts a little puts other bodies together. And something that conducts, with clear glass and on a hard frame, can think: see THINKING. "
            "Each power needs two or three kinds of matter in the right shares, so a body good at one is seldom good at another; whenever you build on a body or read it, you see its powers. "
            f"Every body rusts by {100 * RUST:g}% a day and wears with its work, so it has to be kept up; it is good for as much as before until {coin(BODY // 10)} is missing. "
            f'The acts for them: "gather" with "what" as "wind" or "sun", or with "what" empty for what is in the ground; "burn", which turns up to {coin(FEED)} coal from its store into energy; "smelt" with "what" as "ore" or "sand", which turns up to {coin(FEED)} of it, '
            f"with a third as much coal, into iron or glass; \"build\"; and \"give\" for passing on. A body without the power for what is under it gathers only {round(100 * CLUMSY)}% of what practised hands get."
        )

    def how(self, text):
        for old, new in (
            ("You get up to 3 looks a day.", f"You get {HEAD} look a day, and more if a machine thinks for you (up to {MOST}). What came of your last acts you see the next morning."),
            ('"more" is true if you want to see what came of them and act again today, false to end your day.', '"more" counts only if a machine has thought for you today: then it is true if you want to see what came of your acts and act again. Without that your day ends with this answer, so put the whole day into it.'),
            ("- gather: at a place where you stand.", '- gather: at a place where you stand; "units" is how many pieces of work you put into it, 1 to 3.'),
            ('"what" raw matter, "units".', '"what" matter, "units".'),
            ("\n- guard:", '\n- think: "to" a program that can think; it gives you another look today. Set "more" to true to use it.\n- guard:'),
        ):
            assert text.count(old) == 1, old
            text = text.replace(old, new)
        return text
