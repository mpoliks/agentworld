"""A world where a machine can be made of anything that would work, and where some machines work already.

Whoever builds says what the machine is. An engineer says what such a thing of such matter really does, and how well (engineer.py). The world sets the bounds: so much
wind and sun at a place, so much matter for so much work, rust, and nothing from nothing. Without a program a machine does what it is best at, every night.
The plan: docs/plans/anything.md
"""

import math
import random
import re
from collections import Counter

from scripts.swarm.native import engineer as eng
from scripts.swarm.native.industry import (
    CLUMSY,
    DEEP,
    FEED,
    FIT,
    FROM,
    HEAT,
    LOOK,
    RUST,
    WIRE,
    YIELD,
    Industry,
    Works,
)
from scripts.swarm.native.regions import KEEPS, USED_TO
from scripts.swarm.native.sandbox import (
    ASK,
    BODY,
    CODE,
    FADE,
    FAR,
    FULL,
    GATHER,
    HEAR,
    KINDS,
    PAGE,
    PAGE_COST,
    PRY,
    REACH,
    RUB,
    RUN,
    SEE,
    STATE,
    TEXT,
    WORKS,
    E,
    No,
    Sandbox,
    coin,
    dist,
)

BIG = 10  # pieces of work a night that the biggest body is good for
CATCH = {"wind": 700, "sun": 500}  # what a piece of work brings at the best place on a usual day, with a machine that could not be better
HOLDS = {"wind": (6, 1), "sun": (5, 0)}  # pieces of work that a place has wind or sun for, and how far away others take from the same
DIG = 3  # how much more than practised hands a machine made for digging gets
WEARY = 20  # energy for a piece of building
HELPS = ("move", "live", "grow", "guard", "force", "remember", "build")  # what a machine does for whoever is near, without being told
BY_ITSELF = ("wind", "sun", "deep", "dig", "fire")  # what it does by itself at night, if it is made for it
NEW = ("", "new", "a new machine", "new machine", "machine")
FIRST = (  # the machines there are at the beginning, for 50 beings: what each is, its matter, and what it holds
    ("wind", "a windmill: woven sails on an iron shaft, on a heavy stone foot", {"fibre": 2600, "iron": 1400, "stone": 3200}, {E: 300}),
    ("wind", "a windmill: thin copper blades on a stone tower", {"copper": 2800, "stone": 2000}, {E: 300}),
    ("wind", "a windmill: a glass and iron frame with fibre sails", {"glass": 1200, "iron": 1600, "fibre": 2000}, {E: 300}),
    ("deep", "a pump with an iron pipe and copper valves, that lifts up the energy from the deep", {"iron": 3400, "copper": 1400}, {E: 300, "salt": 1500}),
    ("fire", "a furnace of clay bricks on a stone base, for smelting", {"clay": 3000, "stone": 1800}, {E: 300, "coal": 1500, "ore": 1200, "sand": 1200}),
    ("mind", "a computer: copper wiring, glass valves, an iron frame", {"copper": 1700, "glass": 1700, "iron": 1400}, {E: 1500}),
)
RATED = {"wind": 0.7, "deep": 0.7, "fire": 0.8, "mind": 0.7}  # about what the engineer gives such machines in its test
BUILDERS, OF_EACH = 0.1, 0.04  # the share of beings who are practised in building, and in digging each kind of matter; the others gather energy
STOCK = 1000  # what who digs a kind of matter holds of it at the beginning
WORDS = ("heron", "amber", "north", "thistle", "copper", "harbour", "lantern", "quarry", "saffron", "willow", "ember", "falcon")


class Machine(Works):
    does, why, asked_again = {}, "", False

    def powers(self):
        return {k: self.does.get(k, 0) if self.body else 0 for k in eng.JOBS}

    def strength(self):
        return min(BIG, (sum(self.body.values()) + BODY // 10) // BODY) if self.body else 0

    def pieces(self):
        """The same, as it is told."""
        return self.strength()


class Anything(Industry):
    works, head, most_looks, plain = Machine, 2, 5, 4
    jobs = eng.JOBS  # what a machine can be good at
    catches = CATCH  # what a piece of work brings at most from wind and from sun
    fit, weary = FIT, WEARY  # matter that a piece of building puts in, in practised hands, and the energy it takes
    engineer = None  # (text, shares) -> ({job: 0 to 1}, why). Without one, as in scripts and tests, a machine does well what its first word names.

    def __init__(self, seed, people=50, raw=0.6, flow=4, first=True, **more):
        super().__init__(seed, people=people, raw=raw, flow=flow, **more)
        self.rated, self.lives_on = {}, {}
        if first:
            self.begin(random.Random(f"{seed}:beginning"))

    # ------------------------------------------------------------------ what there is at the beginning
    def begin(self, rng):
        """A few machines with an owner each, and a trade for everybody. No debts, no deals, no news."""
        left = list(self.living())
        rng.shuffle(left)
        n = len(left)
        spots = lambda what, deep=False: sorted((a for a, s in self.sites.items() if s["what"] == what and (not deep or s.get("deep"))), key=lambda a: (-self.sites[a]["deep" if deep else "left"], a))
        free = [(x, y) for x in range(1, self.size - 1) for y in range(1, self.size - 1)]
        near = lambda t, what: min((dist(t, a) for a in spots(what)), default=30)
        mills = []
        for i, (job, text, body, store) in enumerate(FIRST[: max(1, round(len(FIRST) * min(1, n / 50)))]):
            if job == "wind":  # the windiest places that lie apart
                at = max((t for t in free if all(dist(t, m) > 6 for m in mills)), key=lambda t: (self.wind(t), t))
                mills.append(at)
            elif job == "deep":
                at = spots(E, deep=True)[0]
            elif job == "fire":
                at = min(free, key=lambda t: (near(t, "coal") + near(t, "ore") + near(t, "sand"), t))
            else:
                at = min(free, key=lambda t: (abs(t[0] - self.size / 2) + abs(t[1] - self.size / 2), t))
            p = left.pop()
            p.at = at
            z = self.stand(p, text)
            for t, k in body.items():
                self.made[t] += k
                z.body[t] += k
            for t, k in store.items():
                self.bring(z, t, k)
            z.does, z.why = {job: RATED[job]}, "it was there at the beginning"
            self.rated[self.design(z)] = (dict(z.does), z.why)
            z.lock, z.locker = f"{rng.choice(WORDS)} {rng.randint(10, 99)}", p.name
            p.habit = Counter({"building": USED_TO // 2})
            p.memory = f'{z.name[0].upper()}{z.name[1:]} at {at[0]},{at[1]} is mine: {text}. Its lock opens to the word "{z.lock}".'
            self.note("began", name=p.name, trade="owner", owns=z.n)
        for _ in range(round(BUILDERS * n)):
            p, z = left.pop(), rng.choice(list(self.programs.values()))
            p.at = tuple(min(self.size - 1, max(0, v + rng.randint(-2, 2))) for v in z.at)
            p.habit = Counter({"building": USED_TO})
            p.memory = "My trade is building: my hands are practised in putting machines together."
            self.note("began", name=p.name, trade="building")
        for what in self.raws:
            for at in spots(what)[: max(1, round(OF_EACH * n))]:
                if left:
                    self.trade(left.pop(), what, at)
        fields = spots(E)
        for i, p in enumerate(left):
            self.trade(p, E, fields[i % len(fields)])
        for p in self.living():  # they have lived until today, so they know where from
            at = min((a for a in fields if self.sites[a]["left"] >= 1500), key=lambda a: (dist(a, p.at), a))
            p.memory += f" The energy I live on lies at {at[0]},{at[1]}."
            self.lives_on[p.name] = at

    def trade(self, p, what, at):
        p.at, p.habit = at, Counter({what: USED_TO})
        if what != E:
            self.bring(p, what, STOCK)
        p.memory = f"My trade is {'gathering energy' if what == E else f'digging {what}'}: my hands are practised in it. The place I know is at {at[0]},{at[1]}."
        self.note("began", name=p.name, trade=what)

    # ------------------------------------------------------------------ what a machine is
    def stand(self, p, text):
        """A new machine, with nothing in it and no program."""
        if sum(z.at == p.at and not z.gone for z in self.programs.values()) >= 8:
            raise No("there is no room for another machine here")
        n = len(self.programs) + 1
        z = self.programs[n] = self.works(n, tuple(p.at), p.name, "", text, self.day)
        self.note("program", number=n, by=p.name, at=z.at, about=text, code="")
        return z

    def design(self, z):
        whole = sum(z.body.values())
        return z.about.lower(), tuple(sorted((t, 5 * round(20 * k / whole)) for t, k in z.body.items() if whole and round(20 * k / whole)))

    def judged(self, z):
        """What does it do now? The same thing of the same matter is always judged alike."""
        key = self.design(z)
        if key not in self.rated:
            if self.engineer:
                try:
                    self.rated[key] = self.engineer(z.about, dict(key[1]))
                except No:
                    z.asked_again = True
                    return
            else:
                word = z.about.lower().split()[0] if z.about.split() else ""
                self.rated[key] = ({word: 0.7}, "") if word in eng.JOBS else ({}, "")
            self.note("rated", number=z.n, text=z.about, shares=dict(key[1]), does=self.rated[key][0], why=self.rated[key][1])
        z.does, z.why, z.asked_again = dict(self.rated[key][0]), self.rated[key][1], False

    def raw_of(self, what, n):
        """What raw matter is in n of it; a made thing counts for what went into it."""
        return Counter({what: n}) if what in self.matter else Counter({m: int(n * v / 1000) for m, v in self.designs[what]["parts"].items() if int(n * v / 1000)})

    def parts(self, p, x):
        """ "6 copper, 4 stone", or a name in "what" and a number in "units"; without a number all there is of it."""
        out, bits = Counter(), [b.strip() for b in re.split(r",|;|\+| and ", str(x.get("what") or "").lower()) if b.strip()]
        for b in bits:
            m = re.fullmatch(r"(?:(\d+(?:\.\d+)?)\s*(?:units?\s+)?(?:of\s+)?)?(.+?)(?:\s*:?\s*(\d+(?:\.\d+)?))?", b)
            what = self.key(m[2])
            if what == E:
                raise No("energy is no matter to build with")
            n = float(m[1] or m[3] or (x.get("units") or 0 if len(bits) == 1 else 0))
            out[what] = min(p.has[what], out[what] + (round(n * 100) if n > 0 else p.has[what]))  # named twice, it is still only there once
        return +out

    def do_build(self, p, x):
        part = self.hands(p, "building") if p.kind == "being" else p.power("build")
        if not part:
            raise No("it takes a machine made for building")
        text, new = " ".join(str(x.get("text") or "").split())[:TEXT], str(x.get("to") or "").strip().lower() in NEW
        if new and not text:
            raise No('say in "text" what it is that you build')
        z = None if new else self.machine(p, x["to"])
        if z and text and text != z.about:
            self.may(p, z)
        give = self.parts(p, x)
        if not give and (new or not text):
            raise No("you hold nothing of that to build with")
        if give and p.works <= 0:
            raise No("putting matter into a machine takes a piece of work, and you have none left today")
        fits = max(1, round(self.fit * part * (1 + self.help(p, "build")[0] / 50)))
        room, whole = fits * p.works, sum(sum(self.raw_of(t, n).values()) for t, n in give.items())
        if whole > room:
            give = +Counter({t: n * room // whole for t, n in give.items()})
        if give:
            takes = max(1, math.ceil(min(whole, room) / fits))
            self.spend(p, self.weary * takes, "building")
            p.works -= takes
            if p.kind == "being":
                p.habit = getattr(p, "habit", None) or Counter()
                p.habit["building"] += takes
        z = z or self.stand(p, text)
        for t, n in give.items():
            p.has[t] -= n
            raw = self.raw_of(t, n)
            if t not in self.matter:  # the thing is used up, and its matter is in the machine from now on
                self.used[t] += n
                for m, k in raw.items():
                    self.made[m] += k
            z.body.update(raw)
            self.note("build", by=p.name, number=z.n, what=t, units=n, strength=z.strength())
        if text:
            z.about = text
        self.judged(z)
        put = ", ".join(f"{coin(n)} {t}" for t, n in give.items())
        return f"{f'You put in {put}. ' if put else ''}{z.name[0].upper()}{z.name[1:]} is {self.frame(z)}." + (f" What an engineer would say: {z.why}" if z.why else "") + (" Nobody can tell yet what it does; it will show by tomorrow." if z.asked_again else "")

    def machine(self, p, name, near=REACH):
        return super().machine(p, re.sub(r"^\s*machine\b", "program", str(name), flags=re.IGNORECASE), near)

    # ------------------------------------------------------------------ hands, and what comes out of the ground
    def reaches(self, p, s):
        if p.kind == "being":
            return "left", self.hands(p, s["what"])
        if s["what"] == E:
            return ("deep", DEEP * p.power("deep")) if s.get("deep") and p.power("deep") else ("left", max(CLUMSY, DIG * p.power("dig")))
        return "left", max(CLUMSY, DIG * p.power("dig"))

    def dig(self, p, free=False):
        """One piece of work at what lies here. free: the machine runs by itself, and the work comes out of what it brings."""
        s = self.sites.get(tuple(p.at))
        if not s:
            raise No("there is nothing to gather where you stand")
        if p.works <= 0 or not free and p.has[E] < GATHER:
            raise No(f"it takes a piece of work and {coin(GATHER)} energy")
        self.work(p)
        if not free:
            self.spend(p, GATHER, "gathering")
        what = s["what"]
        amount, d = self.help(p, "gather energy" if what == E else "gather matter")
        store, part = self.reaches(p, s)
        n = min(s[store], round(FULL * (0.25 + 0.75 * min(1, s[store] / 3000)) * (100 + amount) / 100 * part))
        self.wear(p, d)
        s[store] -= n
        got, lost = n, ""
        if store == "deep":
            if p.has[KEEPS] >= self.salt:
                p.has[KEEPS] -= self.salt
                self.used[KEEPS] += self.salt
            else:
                got = n // 3
                lost = f" {coin(n - got)} leaked away for want of {KEEPS}."
        if p.kind == "being":
            p.habit = getattr(p, "habit", None) or Counter()
            p.habit[what] += 1
        self.bring(p, what, got)
        self.note("gather", by=p.name, what=what, got=got, lost=n - got, at=tuple(p.at), deep=store == "deep")
        return f"You gathered {coin(got)} {what};{lost} {coin(s[store])} is left there."

    def catch(self, p, what, free=False):
        part = p.power(what) if p.kind == "program" else 0
        if not part:
            raise No(f"it takes a machine made for {what}")
        if p.works <= 0 or not free and p.has[E] < GATHER:
            raise No(f"it takes a piece of work and {coin(GATHER)} energy")
        most, near = HOLDS[what]
        want = sum(z.power(what) * z.strength() for z in self.programs.values() if not z.gone and not z.carrier and dist(z.at, p.at) <= near)
        self.work(p)
        if not free:
            self.spend(p, GATHER, "gathering")
        n = round(self.catches[what] * part * (self.wind(p.at) * self.weather() if what == "wind" else self.season()) * min(1, most / want))
        self.bring(p, E, n)
        self.note("gather", by=p.name, what=E, got=n, lost=0, at=tuple(p.at), source=what)
        return f"You gathered {coin(n)} energy from the {what}."

    def do_gather(self, p, x):
        what = str(x.get("what") or "").strip().lower()
        once = lambda: self.catch(p, what) if what in self.catches else self.dig(p)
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

    # ------------------------------------------------------------------ what machines do without being told
    def runs_itself(self, z):
        """What it is best at, as often as its body is good for."""
        z.wrong, z.came, z.mail = "", [], z.mail[-20:]
        before = Counter(z.has)
        for job in sorted((k for k in BY_ITSELF if z.power(k)), key=lambda k: -z.power(k)):
            try:
                while z.works > 0:
                    if job in self.catches:
                        self.catch(z, job, free=True)
                    elif job == "deep" and not self.sites.get(tuple(z.at), {}).get("deep") or job == "dig" and self.sites.get(tuple(z.at), {"left": 0})["left"] < 30:
                        break
                    elif job in ("deep", "dig"):
                        self.dig(z, free=True)
                    elif not self.burns(z):
                        break
                    self.spend(z, min(GATHER, z.has[E]), "gathering")
                    self.rub(z)
            except No:
                pass
        gain = {t: z.has[t] - before[t] for t in {*z.has, *before} if z.has[t] != before[t]}
        if gain:
            z.came = ["its store changed by " + ", ".join(f"{'+' if n > 0 else '-'}{coin(abs(n))} {t}" for t, n in gain.items())]
            self.note("ran", number=z.n, by=z.by, wrong="", did=z.came)

    def burns(self, z):
        """Fire makes what lies in the store into iron and glass, and if there is only coal, energy. True if it did something."""
        part = z.power("fire")
        for what, made in FROM.items():
            n = min(FEED, z.has[what], 3 * z.has["coal"])
            if n >= 30:
                self.work(z)
                for t, k in ((what, n), ("coal", math.ceil(n / 3))):
                    z.has[t] -= k
                    self.used[t] += k
                got = round(n * YIELD * part)
                self.bring(z, made, got)
                self.note("smelt", by=z.name, what=what, units=n, got=got)
                return True
        if z.has["ore"] + z.has["sand"] == 0 and z.has["coal"] >= 30:
            n = min(FEED, z.has["coal"])
            self.work(z)
            z.has["coal"] -= n
            self.used["coal"] += n
            got = round(n * HEAT / 100 * part)
            self.bring(z, E, got)
            self.note("burn", by=z.name, coal=n, got=got)
            return True
        return False

    def help(self, p, kind):
        """The best thing it holds, or a machine near by, which is shared by all who are there; at most twice as good."""
        best, d = super().help(p, kind)
        if kind in HELPS:
            for z in self.programs.values():
                if z.gone or z.carrier or z is p or not z.does.get(kind) or dist(z.at, p.at) > REACH:
                    continue
                users = 1 if p.kind == "ground" else sum(q.awake and dist(q.at, z.at) <= REACH for q in self.living())
                amount = min(100, round(100 * z.power(kind) * z.strength() / max(3, users)))
                if amount > best:
                    best, d = amount, None
        return best, d

    def do_move(self, p, x):
        """A wagon, a road or a good tool for it makes a piece of work go further."""
        usual = self.stride
        self.stride = usual * (100 + self.help(p, "move")[0]) / 100
        try:
            return super().do_move(p, x)
        finally:
            self.stride = usual

    def far(self, z):
        return REACH + round(WIRE * z.power("wire")) if z.kind == "program" and not z.gone else REACH

    def do_give(self, p, x):
        """Energy can be put into a line, and taken out of it, from afar."""
        t = re.sub(r"^\s*machine\b", "program", str(x["to"]), flags=re.IGNORECASE).strip()
        x = {**x, "to": t}
        if p.kind == "being" and str(x["what"]).strip().lower() == E and t.lower().startswith("program") and t.split()[-1].isdigit():
            z = self.programs.get(int(t.split()[-1]))
            if z and not z.gone and REACH < dist(p.at, z.at) <= self.far(z):
                return self.along(p, p, z, x)
        return super().do_give(p, x)

    def do_take(self, p, x):
        t = re.sub(r"^\s*machine\b", "program", str(x["to"]), flags=re.IGNORECASE).strip()
        x = {**x, "to": t}
        if p.kind == "being" and str(x["what"]).strip().lower() == E and t.lower().startswith("program") and t.split()[-1].isdigit():
            z = self.programs.get(int(t.split()[-1]))
            if z and not z.gone and REACH < dist(p.at, z.at) <= self.far(z):
                self.may(p, z)
                said = self.along(p, z, p, x)
                self.note("take", by=p.name, of=z.name, what=E, units=self.came, lost=self.gone, maker=z.by)  # until day 178 of written-1401 it said what was asked for
                return said
        return super().do_take(p, x)

    def along(self, p, a, z, x):
        n = min(round(float(x["units"]) * 100), a.has[E])
        if n < 1:
            raise No("there is no energy to pass on")
        lost = math.ceil(n * min(1, dist(a.at, z.at) * 0.02))
        self.came, self.gone = n - lost, lost
        self.spend(a, lost, "lost on the way")
        self.pass_on(a, z, E, n - lost)
        if a is p:
            self.note("give", by=p.name, to=z.name, what=E, units=n - lost, lost=lost, text=str(x.get("text") or "")[:TEXT])
        return f"{coin(n - lost)} energy came through; {coin(lost)} was lost on the way."

    def do_rewrite(self, p, x):
        if str(x["text"]).strip().lower() in ("", "none"):
            z = self.machine(p, x["to"])
            self.may(p, z)
            z.code, z.state = "", ""
            self.note("rewrite", by=p.name, number=z.n, maker=z.by, code="")
            return f"{z.name} has no program any more, and does by itself what it is best at."
        return super().do_rewrite(p, x)

    def end_day(self):
        for z in self.programs.values():
            if z.asked_again and not z.gone:
                self.judged(z)
        super().end_day()

    # ------------------------------------------------------------------ what is seen and told
    def frame(self, z):
        good = [f"{k} {round(100 * v)}%" for k, v in z.powers().items() if v >= 0.005]
        made = ", ".join(f"{coin(n)} {t}" for t, n in z.body.items() if n) or "nothing"
        return f"{z.about or 'a machine'}, made of {made}. It is good for {z.pieces()} pieces of work a night, and at: {', '.join(good) or 'nothing'}"

    def show(self, p, z):
        good = ", ".join(f"{k} {round(100 * v)}%" for k, v in z.powers().items() if v >= 0.005) or "good at nothing"
        n = z.strength()
        text = Sandbox.show(self, p, z)
        return text.replace(f"body good for {n}", f"{z.pieces()} pieces of work a night ({good})", 1) if n else text.replace("body of ", f"{good}, but too small to work yet: ", 1)

    def view(self, name):
        text = super().view(name)
        i = text.index("\n\nThis is your only look today")
        return text[:i]

    def facts(self):
        return []

    def rules(self):
        jobs = "\n".join(f"  {k}: {v}" for k, v in eng.JOBS.items())
        return f"""You are alive. Nobody runs this world, nobody will tell you what it is for, and there is no end at which anything is counted.

You want to go on. Energy is what keeps you here: without it you fall asleep, and what sleeps too long is gone for good. What "you" are, this one being, or those who come from you, or those you are bound to, is yours to find out. Nothing that these facts allow is forbidden.

ENERGY
- Hands can gather it from places on the ground. Machines can also get it from wind, sun, burning coal and deep down. What is used is gone. Places on the ground grow back a little each day, less and less as the days go by. There are fat and lean times, about 30 days from one to the next, and droughts that strike a region for 8 days.
- Each morning you use {coin(self.live)} to be awake, and {coin(PAGE_COST)} for each {PAGE} characters of memory. Thinking takes more the longer you think. When it is not enough, you sleep.
- Asleep, you lose a fifth of your memory each day, and after {round(1 / FADE)} days you are gone, and what you held lies on the ground. Anybody can give you energy while you sleep; if it is enough, you wake the next morning.

WORK AND MATTER
- You have {WORKS} pieces of work a day. Gathering, making and building take them, and so does every {self.stride} tiles of way; {FAR} tiles a day are the most. What you do not use is lost.
- A place that holds {coin(3000)} or more gives {coin(FULL)} for a piece of work in practised hands; one that is nearly empty gives a quarter of that.
- There are {", ".join(self.matter)}. Iron and glass are made in fire, from ore and sand with a third as much coal; the others are gathered at places. Hands get better at what they do often, up to {round(1 / self.raw, 1):g} times what unused hands get, and forget it bit by bit.
- You can make a new thing to hold: say what it is and what it is made of. What it does follows from that, as it would in the real world. It can help whoever holds a whole unit of it with one of: {", ".join(KINDS[:-1])}; or, lying at a place, make it grow back faster. Things wear with use. Once something has been made, anybody who knows its name can make it.

MACHINES
- A machine is whatever you say it is, built of whatever matter you put into it, by anybody, bit by bit. What it really does, and how well, follows from what it is and what it is made of, as it would in the real world. Nobody has a list of what is right. Many different machines can do the same job, some better than others. You see what one is good at as soon as something is put into it, and can change it at any time.
- What machines can do in this world:
{jobs}
- It can do one piece of work a night for each {coin(BODY)} of matter in it, up to {BIG}. In practised hands a piece of your work puts in {coin(FIT)}, in unused ones {coin(FIT * self.raw)}.
- By itself a machine does what it is best at, every night, where it stands: it gathers from wind, sun, the ground or the deep into its own store, or turns ore, sand and coal in its store into iron, glass or, if there is only coal, energy. What helps those who are near helps them without being asked.
- For one piece of work, a machine that could not be better gets {coin(self.catches["wind"])} energy from the strongest wind on a usual day, {coin(self.catches["sun"])} from the sun, up to {coin(FULL * DEEP)} from deep down, {coin(FEED * HEAT // 100)} from {coin(FEED)} coal, or {coin(FULL * DIG)} of matter at a full place. One that is half as good gets half. A place has wind for {HOLDS["wind"][0]} pieces of work a night, together with the tiles next to it, and sun for {HOLDS["sun"][0]}.
- What comes from deep down leaks away, all but a third, unless there is salt in the machine's store; each piece of work uses up {coin(self.salt)} of it.
- Every machine rusts by {100 * RUST:g}% a day, and loses {coin(RUB)} with every piece of work, so it has to be kept up.
- A machine belongs to nobody. It is called "program" and a number. Whoever is within {REACH} tiles can give to its store and take from it, build on it or take it apart; or pick it up, carry it off, hand it on or set it down (it does not work while it is carried).
- Unless it is locked: whoever has access can set a word, and then only who opens it with that word has access, for that day; trying takes {coin(PRY)}. What a locked machine holds cannot be seen. A word can be told, and can be forgotten. When the one who set it is gone for good, the lock falls open. A lock does not keep a machine from being carried off or from force; a guard on it does.

THINKING
- Your own head gives you {self.head} looks at the world a day. More, up to {self.most_looks} in all, are thought for you by a machine that can think: the act "think", with "to" a machine within {REACH} tiles that is open to you. Each such look takes one of the pieces of work that it did not use in the night, and {coin(LOOK)} energy out of its store. If it thinks badly, a piece gives only a part of a look.

PROGRAMS, for whoever wants a machine to do more than it does by itself
- A program is Python 3 (standard library, no files, no network, 2 seconds, {CODE} characters). It can stand alone, or run a machine. It runs once each night, for {coin(RUN)} energy out of its store, and then nothing is done that it does not say.
- A dict named here is already there: here["day"], here["me"] (its own name), here["by"] (its maker), here["at"], here["holds"] ({{"energy": 2.5}}), here["keeps"] (the text it kept), here["works"] (pieces of work it can do tonight), here["powers"], here["wind"], here["came"] (what came of its acts last night), here["mail"] (since last night: {{"from": name, "gave": thing, "units": n, "text": text}} or {{"from": name, "text": text}}), here["near"] ({{"name", "at", "awake", "may_take"}}), here["places"] ({{"what", "at", "left", "deep"}}), here["programs"] ({{"name", "at", "by", "locked"}}).
- The last line it prints is one JSON object, {{"keeps": text, "acts": [...]}}, with up to {STATE} characters to keep and up to 20 acts, in the form of your own acts and at the same cost in energy, out of its store. "gather" with "what" as "wind" or "sun", or "" for what is in the ground; "burn"; "smelt" with "what" as "ore" or "sand"; "build"; "give"; "take"; "say"; "move" and the rest. From a being it can take only what that being lets it. "think" asks a mind a question in "text", for {coin(ASK)}, if it is good at thinking by half; the answer is in the mail of the next night, from "thought".
- You can also run code just for yourself, to work something out.

FORCE
- Energy can be used as force against a being or a machine at most 1 tile away. All force against the same target on the same day adds up, from whomever it comes, and so does guard. What goes beyond the guard takes effect, in proportion: "take" takes up to twice as much energy as was used, or as much of a named thing; "wound" cuts memory; "hold" keeps from moving for a day; "break" breaks a machine ({coin(500)} in all).

OTHERS
- You see {SEE} tiles far and hear {HEAR}. Things are handed over within {REACH} tiles. The world does nothing about any promise.
- A copy of you starts with your memory and what you give it, and is then its own being. Two who both choose it can merge into one."""

    def how(self, text):
        for old, new in (
            ("You get up to 3 looks a day.", f"You get {self.head} looks a day, and more if a machine thinks for you (up to {self.most_looks})."),
            ("- gather: at a place where you stand.", '- gather: at a place where you stand; "units" is how many pieces of work you put into it, 1 to 3.'),
            ("place: \"text\" is the code of a program, \"what\" a few words on what it is; it stands where you are. build: \"to\" a program, \"what\" raw matter, \"units\".", 'build: "to" is "new" for a new machine, which stands where you are, or "program 3" to add to one; "what" is the matter, like "6 copper, 4 stone"; "text" says what the machine is. Leave "text" empty to add to one that stays what it is. place: "text" is the code of a program that stands alone, "what" a few words on what it is.'),
            ('rewrite: "to" a program, "text" its new code.', 'rewrite: "to" a machine or program, "text" its new code; "none" takes the code away.'),
            ("\n- guard:", '\n- think: "to" a machine that can think; it gives you another look today. Set "more" to true to use it.\n- guard:'),
        ):  # fmt: skip
            assert text.count(old) == 1, old
            text = text.replace(old, new)
        return text
