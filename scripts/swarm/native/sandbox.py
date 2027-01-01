"""The sandbox: physics, the need to survive, and nothing else. Design: docs/plans/sandbox.md

Energy and matter are never made from nothing. Everything else (goods, groups, contracts, money) is for those who live here to make, with programs that live in the world and things
described in words. Amounts are whole hundredths inside, and shown with two decimals.
"""

import json
import math
import random
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction

from scripts.swarm.native import problems
from scripts.swarm.native.world import NAMES

MATTER = ("stone", "clay", "fibre", "metal", "salt")
E = "energy"
SEE, HEAR, REACH, FAR = 4, 4, 2, 6  # tiles: seen, heard, handed over, gone in a day
LIVE, PAGE_COST, GATHER, STEP, TALK, MAKE, PLACE, RUN, TEST = 100, 10, 20, 8, 5, 40, 100, 15, 10  # energy, in hundredths
PAGE, MOST_PAGES, FADE = 400, 12, 0.2  # characters of memory a page; the most; the share lost with each day asleep, of what was there when sleep began
WORKS, CODE, TEXT, STATE = 3, 2500, 400, 1500  # pieces of work a day; characters of a program, of what is said, of what a program keeps
WEAR, STEP_UP, KINDS = 2, 50, ("gather energy", "gather matter", "move", "remember", "guard", "force", "live", "grow")  # what a made thing can help with
FULL = 300  # what one piece of gathering gives at a rich place
BODY, RUB, PRY, ASK = 2400, 30, 10, 50  # matter for each piece of work a machine can do a night, and what each wears away; energy for a try at a lock, and for a question
HANDS = ("gather", "make", "move", "force", "guard", "pick up")  # what takes a body
ALONE = ("give", "take", "say", "place", "build", "open", "lock", "think")  # what does not


class No(Exception):
    pass


def coin(n):
    return f"{n / 100:.2f}"


def units(x, most=10**7):
    n = float(x)
    if not math.isfinite(n) or n <= 0:
        raise No("the units must be more than 0")
    return min(most, round(n * 100))


def dist(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


class Being:
    kind = "being"
    own, trip = 0.0, None  # until when its body is busy with what it did itself; (from, to, begun, done) of a way on foot. Only where ways take their time

    def __init__(self, name, at, day):
        self.name, self.at, self.day = name, at, day
        self.has, self.memory, self.mail, self.news = Counter(), "", [], []
        self.awake, self.asleep, self.gone, self.full = True, 0, None, 0
        self.guard, self.held, self.works, self.gone_today, self.parent = 0, False, WORKS, 0, None
        self.lets = {}  # program number -> {what: most a day}

    def goal(self):
        """Where it will be when it has got where it is going."""
        return self.trip[1] if self.trip else self.at


class Program:
    kind = "program"

    def __init__(self, n, at, by, code, about, day):
        self.n, self.at, self.by, self.code, self.about, self.day = n, at, by, code, about, day
        self.name, self.has, self.state, self.mail, self.guard, self.whole, self.gone, self.wrong = f"program {n}", Counter(), "", [], 0, 500, None, ""
        self.body, self.lock, self.locker, self.opened, self.came, self.carrier = Counter(), "", None, {}, [], None
        self.works, self.gone_today, self.held, self.lets, self.asked = 0, 0, False, {}, None

    def strength(self):
        """Pieces of work a night. No kind of matter counts for more than half of a body."""
        whole = sum(self.body.values())
        return min(WORKS, min(whole, 2 * (whole - max(self.body.values(), default=0))) // BODY)


class Ground:
    kind, name, guard, mail = "ground", "the ground", 0, ()

    def __init__(self, at):
        self.at, self.has = at, Counter()


class Sandbox:
    matter, with_hands = MATTER, HANDS  # other worlds may have more
    recalls, most_looks = False, 3  # is what came of the last acts told the next morning; looks a day
    patience, hears = 0, (10, 12)  # how often an answer that was cut off is asked for again, after which what was told is told again; the most news and words told at once
    more_acts = ()  # what a being can do here besides
    writes = ()  # what an answer has besides, that is kept in books
    looks_back = False  # books come before the acts in an answer, and are about what is over
    live = LIVE  # energy to be awake for a day

    def __init__(self, seed, people=12, size=None, energy=2500, judge=None, mind=None, dearer=0.009, regrow=1.0):
        self.seed, self.rng, self.day, self.log, self.judge, self.mind = seed, random.Random(seed), 1, [], judge, mind
        self.size = size or max(8, round(math.sqrt(people * 8)))
        self.people, self.programs, self.designs, self.ground = {}, {}, {}, {}
        self.dearer, self.regrow, self.trouble, self.used, self.made = dearer, regrow, [], Counter(), Counter()
        self.names, self.uses = list(NAMES), Counter()
        self.rng.shuffle(self.names)
        self.sites = {}
        tiles = [(x, y) for x in range(self.size) for y in range(self.size)]
        self.rng.shuffle(tiles)
        for i in range(max(4, round(people * 0.9))):
            self.sites[tiles.pop()] = {"what": E, "left": self.rng.randint(1500, 4500), "flow": self.rng.randint(90, 330), "most": 5000, "deep": self.rng.randint(8000, 30000) if i % 2 else 0}
        for i in range(max(5, round(people * 0.7))):
            self.sites[tiles.pop()] = {"what": MATTER[i % len(MATTER)], "left": self.rng.randint(2000, 5000), "flow": 150, "most": 6000}
        for _ in range(people):
            p = self.born(self.rng.choice(tiles))
            self.bring(p, E, energy)
        self.morning()

    # ------------------------------------------------------------------ bookkeeping: nothing from nothing
    def bring(self, who, what, n):
        who.has[what] += n
        self.made[what] += n

    def spend(self, who, n, why):
        if who.has[E] < n:
            raise No(f"{why} takes {coin(n)} energy and there is {coin(who.has[E])}")
        who.has[E] -= n
        self.used[E] += n
        self.uses[why] += n

    def pass_on(self, a, z, what, n):
        if a.has[what] < n:
            raise No(f"there is only {coin(a.has[what])} {what} to give")
        a.has[what] -= n
        z.has[what] += n

    def holders(self):
        return [*self.people.values(), *self.programs.values(), *self.ground.values()]

    def audit(self):
        held = Counter()
        for h in self.holders():
            assert all(isinstance(v, int) and v >= 0 for v in h.has.values()), h.has
            held.update(h.has)
            held.update(getattr(h, "body", {}))
        assert held[E] + self.used[E] == self.made[E]
        for m in self.matter:  # what is in made things still counts
            inside = sum(n * self.designs[d]["parts"].get(m, 0) for d, n in held.items() if d in self.designs)
            lost = sum(n * self.designs[d]["parts"].get(m, 0) for d, n in self.used.items() if d in self.designs)
            assert (held[m] + self.used[m]) * 1000 + inside + lost == self.made[m] * 1000, m

    def note(self, kind, **more):
        self.log.append({"day": self.day, "kind": kind, **more})

    def tell(self, p, text):
        if p.kind == "being":
            p.news.append(text)

    def born(self, at, parent=None):
        name = self.names.pop() if self.names else ""
        while not name or name in self.people:
            name = "".join(self.rng.choice(x) for x in (("Ba", "Do", "Fe", "Gi", "Ka", "Lu", "Mo", "Ne", "Pa", "Ri", "So", "Tu", "Va", "Yo"), ("l", "m", "n", "r", "s", "v"), ("a", "e", "in", "o", "ur", "is", "ek")))
        p = self.people[name] = Being(name, at, self.day)
        p.parent = parent
        return p

    def living(self):
        return [p for p in self.people.values() if not p.gone]

    def awake(self):
        return [p for p in self.living() if p.awake]

    # ------------------------------------------------------------------ finding things
    def key(self, what):
        t = " ".join(str(what).lower().split())
        if t == E or t in self.matter or t in self.designs:
            return t
        raise No(f'there is no such thing as "{t[:40]}"')

    def find(self, p, name, near=REACH):
        t = " ".join(str(name).split())
        if t.lower().startswith("program") and t.split()[-1].isdigit():
            q = self.programs.get(int(t.split()[-1]))
        else:
            q = next((v for k, v in self.people.items() if k.lower() == t.lower()), None)
        if q is None or q.gone:
            raise No(f'there is nobody and nothing called "{t[:30]}"')
        if dist(p.at, q.at) > near:
            raise No(f"{q.name} is more than {near} tiles away")
        return q

    def help(self, p, kind):
        """By how much, in parts of 100, the best thing p holds helps, and which."""
        best = max(((self.designs[d]["amount"], d) for d, n in p.has.items() if n >= 100 and d in self.designs and self.designs[d]["helps"] == kind), default=(0, None))
        return best

    def wear(self, p, d):
        if d:
            n = min(p.has[d], WEAR)
            p.has[d] -= n
            self.used[d] += n

    def cost(self, p, kind, n):
        amount, d = self.help(p, kind)
        self.wear(p, d)
        return max(1, round(n * 100 / (100 + amount)))

    # ------------------------------------------------------------------ what a being can do
    def act(self, name, x):
        """One action; returns what came of it, in words."""
        p = self.people[name]
        do = str(x.get("do", ""))
        if do in ("", "nothing"):
            return ""
        if p.gone or not p.awake:
            return "You cannot act."
        try:
            return getattr(self, "do_" + do.replace(" ", "_"), self.unknown)(p, x) or "Done."
        except No as e:
            self.note("refused", by=name, what=do, why=str(e))
            return f"Not done: {e}."
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
            self.note("refused", by=name, what=do, why="unclear")
            return "Not done: it was unclear."

    def unknown(self, p, x):
        raise No(f'there is no action "{str(x["do"])[:20]}"')

    def work(self, p):
        if p.works <= 0:
            raise No(f"{WORKS} pieces of work a day are the most")
        p.works -= 1

    def do_gather(self, p, x):
        s = self.sites.get(p.at)
        if not s:
            raise No("there is nothing to gather where you stand")
        if p.works <= 0 or p.has[E] < GATHER:
            raise No(f"it takes one of your {WORKS} pieces of work a day and {coin(GATHER)} energy")
        self.work(p)
        self.spend(p, GATHER, "gathering")
        amount, d = self.help(p, "gather energy" if s["what"] == E else "gather matter")
        store = "deep" if p.kind == "program" and s.get("deep") else "left"
        n = min(s[store], round(FULL * (0.25 + 0.75 * min(1, s[store] / 3000)) * (100 + amount) / 100))
        self.wear(p, d)
        s[store] -= n
        self.bring(p, s["what"], n)
        self.note("gather", by=p.name, what=s["what"], got=n, at=p.at, deep=store == "deep")
        return f"You gathered {coin(n)} {s['what']}; {coin(s[store])} is left there."

    def do_move(self, p, x):
        to = tuple(int(v) for v in str(x["to"]).replace(",", " ").split()[:2])
        if p.held:
            raise No("you are held today")
        if len(to) != 2 or not all(0 <= v < self.size for v in to):
            raise No("that is outside the world")
        far = dist(p.at, to)
        if far + p.gone_today > FAR:
            raise No(f"{FAR} tiles a day are the most")
        borne = [z for z in self.programs.values() if z.carrier == p.name and not z.gone]
        load = (sum(n for t, n in p.has.items() if t != E) + sum(sum(z.body.values()) + sum(n for t, n in z.has.items() if t != E) for z in borne) + sum(getattr(p, "body", {}).values())) // 1000  # each 10 units carried make a tile dearer
        self.spend(p, self.cost(p, "move", far * (STEP + load)) if far else 0, "moving")
        p.gone_today += far
        p.at = to
        for z in borne:
            z.at = to
        self.note("move", by=p.name, to=to)
        return f"You are at {to[0]},{to[1]}."

    def machine(self, p, name, near=REACH):
        z = self.find(p, name, near)
        if z.kind != "program":
            raise No(f"{z.name} is no program")
        return z

    def do_give(self, p, x):
        if str(x["what"]).lower().startswith("program"):
            z = self.machine(p, x["what"], 0)
            if z.carrier != p.name:
                raise No(f"you do not carry {z.name}")
            down = str(x["to"]).strip().lower() == "ground"
            q = None if down else self.find(p, x["to"])
            if q is not None and q.kind != "being":
                raise No("it can be handed to a being, or set down on the ground")
            z.carrier, z.at = (None, p.at) if down else (q.name, q.at)
            self.note("handed", by=p.name, number=z.n, to="ground" if down else q.name)
            if q:
                self.tell(q, f"{p.name} handed you {z.name}." + (f' "{str(x["text"])[:TEXT]}"' if x.get("text") else ""))
            return f"{z.name} stands here now." if down else f"{q.name} carries {z.name} now."
        what, n = self.key(x["what"]), units(x["units"])
        if str(x["to"]).strip().lower() == "ground":
            z = self.ground.setdefault(p.at, Ground(p.at))
        else:
            z = self.find(p, x["to"])
        if z is p:
            raise No("that is yourself")
        self.pass_on(p, z, what, n)
        self.note("give", by=p.name, to=z.name, what=what, units=n, text=str(x.get("text") or "")[:TEXT])
        self.tell(z, f"{p.name} gave you {coin(n)} {what}." + (f' "{str(x["text"])[:TEXT]}"' if x.get("text") else ""))
        if z.kind == "program":
            z.mail.append({"from": p.name, "gave": what, "units": n / 100, "text": str(x.get("text") or "")[:TEXT]})
        return f"You gave {z.name} {coin(n)} {what}."

    def do_pick_up(self, p, x):
        if str(x["what"]).lower().startswith("program"):
            z = self.machine(p, x["what"])
            if z is p or z.carrier:
                raise No(f"{z.name} is carried already")
            if z.guard:
                raise No(f"{z.name} is guarded")
            z.carrier, z.at = p.name, p.at
            self.note("carried off", by=p.name, number=z.n, maker=z.by)
            return f"You carry {z.name}."
        g = self.ground.get(p.at)
        if not g:
            raise No("nothing lies here")
        what = self.key(x["what"])
        n = min(units(x["units"]), g.has[what])
        if not n:
            raise No(f"no {what} lies here")
        self.pass_on(g, p, what, n)
        self.note("picked up", by=p.name, what=what, units=n)
        return f"You picked up {coin(n)} {what}."

    def do_say(self, p, x):
        text, to = str(x["text"]).strip()[:TEXT], str(x["to"]).strip()
        if not text:
            raise No("there was nothing to say")
        ears = [q for q in self.people.values() if q is not p and q.awake and not q.gone and dist(p.at, q.at) <= HEAR] if to.lower() in ("", "all", "everyone", "anyone") else [self.find(p, to, HEAR)]
        if not ears:
            raise No("nobody is near enough to hear")
        self.spend(p, math.ceil(TALK * len(text) / 100), "speaking")
        for q in ears:
            q.mail.append({"from": p.name, "text": text} if q.kind == "program" else f"{p.name} said{'' if len(ears) == 1 and to else ' to all near'} (day {self.day}): {text}")
        self.note("say", by=p.name, to=[q.name for q in ears] if len(ears) < 4 else f"{len(ears)} near", text=text)
        return f"{len(ears)} heard you."

    def do_remember(self, p, x):
        text = str(x["text"])
        if len(text) > PAGE * MOST_PAGES:
            raise No(f"{PAGE * MOST_PAGES} characters are the most")
        p.memory = text
        self.note("remember", by=p.name, text=text)
        return f"Your memory is now {len(text)} characters."

    def do_guard(self, p, x):
        n = units(x["units"])
        z = p if str(x["to"]).strip().lower() in ("", "self", "me", p.name.lower()) else self.find(p, x["to"])
        self.spend(p, n, "guarding")
        z.guard += round(n * (100 + self.help(p, "guard")[0]) / 100)
        self.wear(p, self.help(p, "guard")[1])
        self.note("guard", by=p.name, on=z.name, units=n, guard=z.guard)
        return f"The guard on {z.name} is now {coin(z.guard)}."

    def do_force(self, p, x):
        """what: take, wound, hold or break. Settled when all have acted."""
        z, n, aim = self.find(p, x["to"], 1), units(x["units"]), str(x["what"]).split(" ")[0].lower()
        if z is p or aim not in ("take", "wound", "hold", "break") or (aim == "break") != (z.kind == "program") and aim != "take" or z is p:
            raise No('force can "take", "wound" or "hold" a being, and "take" from or "break" a program')
        self.spend(p, n, "force")
        amount, d = self.help(p, "force")
        self.wear(p, d)
        self.blows.append((p, z, round(n * (100 + amount) / 100), aim, str(x["what"]).split(" ", 1)[1] if " " in str(x["what"]) else E))
        self.note("force", by=p.name, on=z.name, units=n, aim=str(x["what"])[:40])
        return "What it does shows when everybody has acted."

    def do_make(self, p, x):
        """text: what it is; what: its name; to: the parts, like "2 stone, 1 fibre" for one unit."""
        name, text, parts = " ".join(str(x["what"]).lower().split())[:30], str(x["text"]).strip()[:TEXT], Counter()
        old, n = self.designs.get(name), units(x["units"], 2000)
        if not old:
            for bit in str(x["to"]).lower().replace(" and ", ",").split(","):
                k, _, what = bit.strip().partition(" ")
                parts[self.key(what)] += units(k, 2000)
            if E in parts or not parts or not name or not text or name in self.matter or name in (E, "ground") or name.startswith("program") or name.replace(".", "").isdigit():
                raise No("a new thing needs a name of its own, a description, and parts such as \"2 stone, 1 fibre\"; energy cannot be a part")
        per = old["from"] if old else dict(parts)
        need = {t: math.ceil(k * n / 100) for t, k in per.items()}
        if any(k * n % 100 for k in per.values()):
            raise No("the parts must come out in whole hundredths")
        for t, k in need.items():
            if p.has[t] < k:
                raise No(f"it takes {coin(k)} {t} and you have {coin(p.has[t])}")
        if p.works <= 0 or p.has[E] < MAKE:
            raise No(f"it takes one of your {WORKS} pieces of work a day and {coin(MAKE)} energy")
        if not old:
            self.invent(p, name, text, per)
        self.work(p)
        self.spend(p, MAKE, "making")
        for t, k in need.items():
            p.has[t] -= k
        p.has[name] += n
        self.note("make", by=p.name, thing=name, units=n)
        return f"You made {coin(n)} {name}. {self.about(name)}"

    def invent(self, p, name, text, per):
        """A judge says what a new thing helps with; how much it can help is bounded here, by its matter and by what it is made from."""
        inside, level = Counter(), 0
        for t, k in per.items():
            if t in self.designs:
                level = max(level, self.designs[t]["level"])
                for m, v in self.designs[t]["parts"].items():
                    inside[m] += Fraction(k * v, 100)
            else:
                inside[t] += k * 10
        said = self.judge(name, text, {t: k / 100 for t, k in per.items()}) if self.judge else {}
        helps = said.get("helps") if said.get("helps") in KINDS else "nothing"
        below = max((self.designs[t]["amount"] for t in per if t in self.designs and self.designs[t]["helps"] == helps), default=0)
        bulk = sum(per.values()) / 100
        most = min(300, below + round(STEP_UP * min(1, bulk / 3)))
        good = said.get("good")
        amount = round(most * min(10, max(0, good)) / 10) if helps != "nothing" and isinstance(good, (int, float)) else 0
        self.designs[name] = {"text": text, "from": dict(per), "parts": dict(inside), "level": level + 1, "helps": helps, "amount": amount, "by": p.name, "day": self.day, "why": str(said.get("why", ""))[:200]}
        self.note("invent", by=p.name, thing=name, text=text, parts={t: k / 100 for t, k in per.items()}, helps=helps, amount=amount, why=self.designs[name]["why"])

    def about(self, name):
        d = self.designs[name]
        return (f"Who holds 1.00 of it is {d['amount']}% better at: {d['helps']}." if d["amount"] and d["helps"] != "grow" else f"A place where 1.00 of it lies grows back {d['amount']}% faster." if d["amount"] else "It helps with nothing the world knows of.") + " One unit is made of " + ", ".join(f"{coin(k)} {t}" for t, k in d["from"].items()) + "."

    def do_place(self, p, x):
        code = str(x["text"]).strip()
        if not code or len(code) > CODE:
            raise No(f"a program needs 1 to {CODE} characters")
        if sum(z.at == p.at and not z.gone for z in self.programs.values()) >= 8:
            raise No("there is no room for another program here")
        self.spend(p, PLACE, "placing a program")
        n = len(self.programs) + 1
        self.programs[n] = Program(n, p.at, p.name, code, str(x["what"])[:80], self.day)
        self.note("program", number=n, by=p.name, at=p.at, about=str(x["what"])[:80], code=code)
        return f"Program {n} stands at {p.at[0]},{p.at[1]}. It holds nothing yet."

    def may(self, p, z):
        if z is not p and z.lock and z.opened.get(p.name) != self.day:
            raise No(f"{z.name} is locked, and you have not opened it today")

    def do_open(self, p, x):
        z = self.machine(p, x["to"])
        if not z.lock:
            return f"{z.name} is not locked."
        self.spend(p, PRY, "trying locks")
        good = str(x["text"]).strip() == z.lock
        self.note("open", by=p.name, number=z.n, good=good)
        if not good:
            raise No("that is not the word")
        z.opened[p.name] = self.day
        return f"{z.name} is open to you today."

    def do_lock(self, p, x):
        z = self.machine(p, x["to"])
        self.may(p, z)
        z.lock = str(x["text"]).strip()[:80]
        z.locker, z.opened = p.name, {p.name: self.day}
        self.note("lock", by=p.name, number=z.n, on=bool(z.lock))
        return f"{z.name} now opens only to that word." if z.lock else f"{z.name} is open to anybody."

    def do_rewrite(self, p, x):
        z, code = self.machine(p, x["to"]), str(x["text"]).strip()
        self.may(p, z)
        if not code or len(code) > CODE:
            raise No(f"a program needs 1 to {CODE} characters")
        self.spend(p, PLACE, "placing a program")
        z.code, z.about = code, str(x.get("what") or z.about)[:80]
        self.note("rewrite", by=p.name, number=z.n, maker=z.by, code=code)
        return f"{z.name} now runs this code. It keeps what it kept."

    def do_build(self, p, x):
        z, what, n = self.machine(p, x["to"]), self.key(x["what"]), units(x["units"])
        if what not in self.matter:
            raise No("a body is built of " + ", ".join(self.matter))
        if p.has[what] < n:
            raise No(f"there is only {coin(p.has[what])} {what}")
        p.has[what] -= n
        z.body[what] += n
        self.note("build", by=p.name, number=z.n, what=what, units=n, strength=z.strength())
        return f"The body of {z.name} is now {self.frame(z)}."

    def frame(self, z):
        return (", ".join(f"{coin(n)} {t}" for t, n in z.body.items() if n) or "nothing") + f": good for {z.strength()} pieces of work a night"

    def do_take(self, p, x):
        z, what, n = self.find(p, x["to"]), self.key(x["what"]), units(x["units"])
        if z.kind == "being":
            can = z.lets.get(getattr(p, "n", 0), {}).get(what, 0) if p.kind == "program" else 0
            taken = self.taken[p.name, z.name, what]
            if n > can - taken:
                raise No(f"{z.name} lets you take {coin(can - taken)} more today")
        elif z is p:
            raise No("that is yourself")
        else:
            self.may(p, z)
        self.pass_on(z, p, what, n)
        self.taken[p.name, z.name, what] += n
        self.note("take", by=p.name, of=z.name, what=what, units=n, maker=getattr(z, "by", None))
        self.tell(z, f"{p.name} took {coin(n)} {what} from you, as you let it.")
        return f"You took {coin(n)} {what} from {z.name}."

    def do_remove(self, p, x):
        z = self.machine(p, x["to"])
        self.may(p, z)
        if z is p:
            raise No("that is yourself")
        p.has.update(z.body)
        z.body.clear()
        for t, n in list(z.has.items()):
            self.pass_on(z, p, t, n)
        z.gone = self.day
        self.note("removed", by=p.name, number=z.n, maker=z.by)
        return f"You took {z.name} apart. Its body and what it held are yours."

    def do_think(self, p, x):
        if p.kind != "program":
            raise No("you can think for yourself")
        if p.asked:
            raise No("one question a night is the most")
        text = str(x["text"]).strip()[:CODE]
        if not text:
            raise No("there was no question")
        self.spend(p, ASK, "questions of programs")
        p.asked = text
        return "The answer comes with the mail of the next night."

    def do_let(self, p, x):
        z, what = self.find(p, x["to"], SEE), self.key(x["what"])
        if z.kind != "program":
            raise No("only a program can be let to take by itself")
        n = round(max(0, float(x["units"])) * 100)
        p.lets.setdefault(z.n, {}).pop(what, None)
        if n:
            p.lets[z.n][what] = n
        self.note("let", by=p.name, program=z.n, what=what, most=n)
        return f"Program {z.n} may now take up to {coin(n)} {what} a day from you."

    def do_read(self, p, x):
        z = self.machine(p, x["to"], SEE)
        self.may(p, z)
        return f"Program {z.n}, by {z.by} ({z.about}):\n{z.code}\nIt keeps: {z.state[:400] or 'nothing'}\nBody: {self.frame(z)}\nLast night: {z.wrong or '; '.join(z.came) or 'nothing'}"

    def do_test(self, p, x):
        """Runs a program for oneself; what it prints comes back."""
        self.spend(p, TEST, "testing")
        text, wrong = self.boxed(str(x["text"]))
        self.note("test", by=p.name, code=str(x["text"])[:CODE], out=text[:300], wrong=wrong)
        return f"It failed: {wrong}" if wrong else f"It printed: {text[:1200]}"

    def do_copy(self, p, x):
        n = units(x["units"])
        if n < 500 or p.has[E] < n + 500:
            raise No("a copy needs at least 5.00 energy of yours, besides 5.00 that it takes to make")
        self.spend(p, 500, "copying")
        q = self.born(p.at, p.name)
        q.memory, q.awake = p.memory, True
        q.works = 0
        self.pass_on(p, q, E, n)
        q.news.append(f"You are a copy of {p.name}, made on day {self.day}, with the same memory.")
        self.note("born", by=p.name, name=q.name, units=n)
        return f"{q.name} is there, with your memory and {coin(n)} energy."

    def do_merge(self, p, x):
        z = self.find(p, x["to"], 1)
        if z.kind != "being":
            raise No("only beings can merge")
        self.wants[p.name] = z.name
        if self.wants.get(z.name) != p.name:
            self.tell(z, f"{p.name} wants to merge into one with you. If you choose the same today or tomorrow, {p.name} goes on in you.")
            return f"{z.name} has to choose the same."
        # the one who asked first goes on in the other
        for t, n in list(z.has.items()):
            self.pass_on(z, p, t, n)
        p.memory = (p.memory + "\n" + z.memory)[: PAGE * MOST_PAGES]
        z.gone, z.awake = "merged", False
        for m in self.programs.values():
            m.locker, m.carrier = p.name if m.locker == z.name else m.locker, p.name if m.carrier == z.name else m.carrier
            m.at = p.at if m.carrier == p.name else m.at
        self.note("merged", by=p.name, name=z.name)
        return f"{z.name} goes on in you, with all it held and remembered."

    # ------------------------------------------------------------------ programs
    def boxed(self, code, given=None):
        """Runs code in the closed box; it finds what it is given in the name `here`."""
        if len(code) > CODE:
            return "", f"{CODE} characters are the most"
        return problems.run("import json as _j\nhere = _j.loads(" + repr(json.dumps(given or {})) + ")\n" + code, most=12000)

    def sight(self, z):
        near = [q for q in self.living() if dist(q.at, z.at) <= SEE]
        return {"day": self.day, "me": z.name, "by": z.by, "at": list(z.at), "holds": {t: n / 100 for t, n in z.has.items() if n}, "keeps": z.state, "mail": z.mail[-20:], "works": z.works, "came": z.came,
                "places": [{"what": k["what"], "at": list(at), "left": k["left"] / 100, "deep": k.get("deep", 0) / 100} for at, k in self.sites.items() if dist(at, z.at) <= SEE],
                "programs": [{"name": q.name, "at": list(q.at), "by": q.by, "locked": bool(q.lock)} for q in self.programs.values() if q is not z and not q.gone and dist(q.at, z.at) <= SEE][:20],
                "near": [{"name": q.name, "at": list(q.at), "awake": q.awake, "may_take": {t: n / 100 for t, n in q.lets.get(z.n, {}).items()}} for q in near][:20]}  # fmt: skip

    def run_programs(self):
        ready = []
        for z in self.programs.values():
            if z.gone:
                continue
            z.works, z.gone_today = z.strength(), 0
            if z.carrier:
                z.wrong, z.came = "it does not run while it is carried", []
                continue
            if not z.code:  # only in worlds where a machine needs no program
                self.runs_itself(z)
                continue
            try:
                self.spend(z, RUN, "running programs")
            except No:
                z.wrong, z.came, z.mail = "it had no energy to run", [], z.mail[-20:]
                continue
            ready.append((z, self.sight(z)))
            z.mail = []
        with ThreadPoolExecutor(4) as pool:
            got = list(pool.map(lambda r: self.boxed(r[0].code, r[1]), ready))
        rows = list(zip([z for z, _ in ready], got, strict=True))
        self.rng.shuffle(rows)
        for z, (text, wrong) in rows:
            z.wrong = wrong
            try:
                said = json.loads(text.strip().split("\n")[-1]) if text.strip() and not wrong else {}
            except (ValueError, RecursionError):
                z.wrong, said = "its last line was not JSON", {}
            said = said if isinstance(said, dict) else {}
            if "keeps" in said:
                z.state = (said["keeps"] if isinstance(said["keeps"], str) else json.dumps(said["keeps"]))[:STATE]
            acts, z.came = said.get("acts"), []
            for x in (acts if isinstance(acts, list) else [])[:20]:
                if z.gone:
                    break
                if z.carrier:  # picked up tonight by another machine, before its turn or in it; what the run took is spent
                    z.wrong = "it was picked up in the night and stopped"
                    break
                z.came.append(self.program_act(z, x))
            self.note("ran", number=z.n, by=z.by, wrong=z.wrong, did=z.came)
        asked = [z for z in self.programs.values() if z.asked and not z.gone]
        with ThreadPoolExecutor(16) as pool:
            said = list(pool.map(lambda z: self.mind(z.asked) if self.mind else "", asked))
        for z, text in zip(asked, said, strict=True):
            self.note("thought", number=z.n, by=z.by, asked=z.asked, said=text[:800])
            z.mail.append({"from": "thought", "text": text[:800]})
            z.asked = None

    def program_act(self, z, x):
        """The same acts as a being's, at the same cost; what takes hands takes a body."""
        do = str(x.get("do", "")) if isinstance(x, dict) else ""
        try:
            if do not in self.with_hands + ALONE:
                raise No(f'a program cannot "{do[:20]}"')
            if do in self.with_hands and not z.strength():
                raise No(f"it takes a body to {do}")
            full = {"to": "", "what": "", "units": 0, "text": "", **x}
            before = z.works
            said = getattr(self, "do_" + do.replace(" ", "_"))(z, full) or "done"
            if z.works < before or do in ("move", "force", "guard"):
                self.rub(z)
            return f"{do}: {said}"
        except No as e:
            return f"not done: {do}: {e}"
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
            return f"not done: {do}: unclear"

    def rub(self, z):
        """Work wears a body."""
        t, n = z.body.most_common(1)[0]
        n = min(n, RUB)
        z.body[t] -= n
        self.used[t] += n

    # ------------------------------------------------------------------ night
    def settle(self):
        by = {}
        for blow in self.blows:
            by.setdefault(id(blow[1]), []).append(blow)
        for rows in by.values():
            z, n = rows[0][1], sum(r[2] for r in rows)
            through = max(0, n - z.guard)
            z.guard = max(0, z.guard - n)
            if z.gone:
                continue
            for p, _, k, aim, what in rows:
                part, did = through * k // n if n else 0, "nothing"
                if not part:
                    pass
                elif aim == "take":
                    t = what if what in z.has else E
                    took = min(z.has[t], part * 2 if t == E else part)
                    self.pass_on(z, p, t, took)
                    did = f"took {coin(took)} {t}"
                elif aim == "wound":
                    cut = min(len(z.memory), part * 2)
                    z.memory = z.memory[: len(z.memory) - cut]
                    did = f"cut {cut} characters of memory"
                elif aim == "hold" and part >= 100:
                    z.held, did = self.day + 1, "holds it for a day"
                elif aim == "break":
                    z.whole -= part
                    did = f"broke {coin(part)} of it"
                self.tell(p, f"Your force against {z.name}: {did}.")
                self.tell(z, f"{p.name} used force against you: {did}.")
                self.note("blow", by=p.name, on=z.name, aim=aim, did=did)
            if z.kind == "program" and z.whole <= 0:
                z.gone = self.day
                self.fall(z)
                self.note("broken", number=z.n)

    def fall(self, z):
        if z.kind == "program":
            z.has.update(z.body)
            z.body.clear()
        else:
            for m in self.programs.values():
                if m.carrier == z.name:
                    m.carrier = None
                if m.locker == z.name and m.lock:  # a word dies with the one who set it
                    m.lock = ""
                    self.note("lock fell", number=m.n, by=z.name)
        g = self.ground.setdefault(z.at, Ground(z.at))
        for t, n in list(z.has.items()):
            self.pass_on(z, g, t, n)

    def springs(self, at, n):
        """What of n that would grow back at a place really comes."""
        return n

    def season(self):
        return 1 + 0.45 * math.sin(2 * math.pi * self.day / 30)

    def morning(self):
        self.blows, self.taken = [], Counter()
        self.wants = getattr(self, "wants", {}) if self.day % 2 else {}

    def end_day(self):
        self.run_programs()
        self.settle()
        fade = (1 - self.dearer) ** self.day
        self.trouble = [t for t in self.trouble if t[2] > self.day]
        if self.rng.random() < 0.08:
            t = (self.rng.randrange(self.size), self.rng.randrange(self.size))
            self.trouble.append((t, 3, self.day + 8))
            self.note("drought", at=t)
        for at, s in self.sites.items():
            bad = any(dist(at, t) <= r for t, r, _ in self.trouble)
            lies, tool = self.ground.get(at), (0, None)
            if lies:
                tool = self.help(lies, "grow")
                self.wear(lies, tool[1])
            grow = (100 + tool[0]) / 100 * s["flow"] * self.regrow * (fade * self.season() if s["what"] == E else 1) * (0.1 if bad else 1)
            s["left"] = min(max(s["left"], round(s["most"])), s["left"] + self.springs(at, round(grow)))
        for z in [*self.people.values(), *self.programs.values()]:
            z.guard -= z.guard // 10
        self.day += 1
        for p in self.living():
            p.works, p.gone_today, p.held = WORKS, 0, p.held if p.held and p.held >= self.day else False
            pages = math.ceil(len(p.memory) / PAGE)
            need = self.cost(p, "live", self.live) + (self.cost(p, "remember", PAGE_COST * pages) if pages else 0)
            if p.has[E] >= need:
                self.spend(p, need, "staying awake")
                if p.asleep:
                    self.note("woke", name=p.name, after=p.asleep)
                    p.news.append(f"You slept for {p.asleep} days.")
                p.awake, p.asleep = True, 0
                continue
            if not p.asleep:
                p.full = max(PAGE, len(p.memory))
                self.note("asleep", name=p.name)
            p.awake, p.asleep = False, p.asleep + 1
            keep = p.full - math.ceil(p.full * FADE * p.asleep)
            p.memory = p.memory[: max(0, keep)]
            if keep <= 0:
                p.gone = "died"
                self.fall(p)
                self.note("died", name=p.name, day_born=p.day)
        self.note("day", people={p.name: [list(p.at), int(p.awake), p.has[E], len(p.memory)] for p in self.living()}, left=sum(s["left"] for s in self.sites.values() if s["what"] == E),
                  programs={z.n: [list(z.at), {t: n for t, n in z.has.items() if n}, z.strength(), int(bool(z.lock)), z.carrier] for z in self.programs.values() if not z.gone})  # fmt: skip
        self.audit()
        self.morning()

    # ------------------------------------------------------------------ what a being is told
    def looks(self, p):
        """How often p can look at the world today."""
        return self.most_looks

    def how(self, text):
        """The runner's words on how a day goes, as they hold in this world."""
        return text

    def rules(self):
        return f"""You are alive. Nobody runs this world, nobody will tell you what it is for, and there is no end at which anything is counted.

You want to go on. Energy is what keeps you here: without it you fall asleep, and what sleeps too long is gone for good. What "you" are, this one being, or those who come from you, or those you are bound to, is yours to find out. Nothing that these facts allow is forbidden.

ENERGY
- It comes from places on the ground and from nowhere else, and what is used is gone. Every place grows back a little each day, less and less as the days go by. There are fat and lean times, about 30 days from one to the next, and droughts that strike a region for 8 days.
- Each morning you use {coin(self.live)} to be awake, and {coin(PAGE_COST)} for each {PAGE} characters of memory. Thinking takes more the longer you think. When it is not enough, you sleep.
- Asleep, you lose a fifth of your memory each day, and after {round(1 / FADE)} days you are gone, and what you held lies on the ground. Anybody can give you energy while you sleep; if it is enough, you wake the next morning.

MATTER AND MADE THINGS
- There are {", ".join(self.matter)}. They come from places too, and are never used up but by wear.
- You can make a new thing: say what it is and what it is made of. What it does follows from what it is and what it is made of, as it would in the real world. A thing can help whoever holds a whole unit of it with one of: {", ".join(KINDS[:-1])}. A thing that helps to {KINDS[-1]} makes a place grow back faster while a whole unit of it lies on the ground there. It helps more the more fitting it is and the more matter is in it, and a thing made of
  other things can help more than they did. Things wear a little with use. Once something has been made, anybody who knows its name can make it.

PROGRAMS
- Anybody can place a program in the world. It is Python 3 (standard library, no files, no network, 2 seconds, {CODE} characters). It is a thing that stands at a place, with a store and a text it keeps, and it runs once each night if it holds {coin(RUN)} energy to run on.
- With a body it can also work with its hands. A body is built of raw matter, by anybody, bit by bit: each {coin(BODY)} of matter, no more than half of it of one kind, is good for one piece of work a night, up to {WORKS}. Each piece of work wears away {coin(RUB)} of the body. Made things in its store help it as they help you.
- Under some energy places there is more energy, deep down, that does not grow back. Only a program with a body can gather it.
- A program belongs to nobody. Whoever is within {REACH} tiles can take from its store, read and rewrite it, build on it or take it apart; or pick it up, carry it off, hand it on or set it down (it does not run while carried, and its weight makes the way dearer).
- Unless it is locked: whoever has access can set a word, and then only who opens it with that word has access, for that day. What a locked program holds and does cannot be seen. A word can be told, and can be forgotten. When the one who set it is gone for good, the lock falls open. A lock does not keep a program from being carried off or from force; a guard on it does.
- In its code a dict named here is already there: here["day"], here["me"] (its own name), here["by"] (its maker), here["at"], here["holds"] ({{"energy": 2.5}}), here["keeps"] (the text it kept), here["works"] (pieces of work it can do tonight), here["came"] (what came of its acts last night), here["mail"] (since last night: {{"from": name, "gave": thing, "units": n, "text": text}} or
  {{"from": name, "text": text}}), here["near"] ({{"name", "at", "awake", "may_take"}}), here["places"] ({{"what", "at", "left", "deep"}}), here["programs"] ({{"name", "at", "by", "locked"}}).
- The last line it prints is one JSON object, {{"keeps": text, "acts": [...]}}, with up to {STATE} characters to keep and up to 20 acts, in the form of your own acts and at the same cost in energy, out of its store. Without a body: {", ".join(ALONE)}. With a body also: {", ".join(HANDS)}. It gathers where it stands, and what it gathers is in its store. From a being it can take only what that
  being lets it. "think" asks a mind a question in "text", for {coin(ASK)}; the answer is in the mail of the next night, from "thought".
- You can also run code just for yourself, to work something out.

FORCE
- Energy can be used as force against a being or a program at most 1 tile away. All force against the same target on the same day adds up, from whomever it comes, and so does guard. What goes beyond the guard takes effect, in proportion: "take" takes up to twice as much energy as was used, or as much of a named thing; "wound" cuts memory; "hold" keeps from moving
  for a day; "break" breaks a program ({coin(500)} in all).

OTHERS
- You see {SEE} tiles far and hear {HEAR}. Things are handed over within {REACH} tiles. The world does nothing about any promise.
- A copy of you starts with your memory and what you give it, and is then its own being. Two who both choose it can merge into one."""

    def about_site(self, at):
        s = self.sites[at]
        return f"{s['what']} at {at[0]},{at[1]} ({coin(s['left'])} there" + (f", {coin(s['deep'])} deep down" if s.get("deep") else "") + ")"

    def show(self, p, z):
        t = f"{z.name} " + ("carried by " + ("you" if z.carrier == p.name else z.carrier) if z.carrier else f"at {z.at[0]},{z.at[1]}") + f", by {z.by} ({z.about})"
        t += f", body good for {z.strength()}" if z.strength() else f", body of {coin(sum(z.body.values()))}" if z.body else ""
        t += f", guard {coin(z.guard)}" if z.guard else ""
        if z.lock and z.opened.get(p.name) != self.day:
            return t + ", locked"
        t += (", open to you today" if z.lock else ", open to anybody") + ", holds " + (", ".join(f"{coin(n)} {k}" for k, n in z.has.items() if n) or "nothing")
        return t + (f', last night: {(z.wrong or " / ".join(z.came))[:240]}' if (z.wrong or z.came) and z.by == p.name else "")

    def view(self, name):
        p = self.people[name]
        L = [f"DAY {self.day}. You are {name}, at {p.at[0]},{p.at[1]} in a world of {self.size} by {self.size} tiles." + (f" You come from {p.parent}." if p.parent else "") + (" You are held today." if p.held else "")]
        L.append(f"You hold {coin(p.has[E])} energy" + "".join(f", {coin(n)} {t}" for t, n in p.has.items() if n and t != E) + f". Guard on you: {coin(p.guard)}. Pieces of work left today: {p.works}.")
        L += [f"- {t}: {self.about(t)}" for t, n in p.has.items() if n and t in self.designs][:12]
        L.append(f"\nYOUR MEMORY ({len(p.memory)} characters)\n{p.memory or '(empty)'}")
        got = p.news[-self.hears[0] :] + p.mail[-self.hears[1] :]
        p.news, p.mail = [], []
        L.append("\nSINCE YOU LAST LOOKED\n" + ("\n".join(f"- {t}" for t in got) or "Nothing reached you."))
        L.append("\nIN SIGHT")
        L.append("Places: " + ("; ".join(self.about_site(at) + (" HERE" if at == p.at else "") for at in sorted((a for a in self.sites if dist(a, p.at) <= SEE), key=lambda a: dist(a, p.at))) or "none") + ".")
        near = sorted((q for q in self.living() if q is not p and dist(q.at, p.at) <= SEE), key=lambda q: dist(q.at, p.at))
        L.append("Beings: " + ("; ".join(f"{q.name} at {q.at[0]},{q.at[1]}" + (f", asleep for {q.asleep} days" if not q.awake else "") + (f", guard {coin(q.guard)}" if q.guard else "") for q in near[:20]) or "none") + (f"; and {len(near) - 20} more" if len(near) > 20 else "") + ".")
        built = [z for z in self.programs.values() if not z.gone and dist(z.at, p.at) <= SEE]
        L.append("Programs: " + ("; ".join(self.show(p, z) for z in sorted(built, key=lambda z: (z.by != name, dist(z.at, p.at)))[:12]) or "none") + ".")
        lies = [f"{', '.join(f'{coin(n)} {t}' for t, n in g.has.items() if n)} at {at[0]},{at[1]}" for at, g in self.ground.items() if dist(at, p.at) <= SEE and any(g.has.values())]
        if lies:
            L.append("On the ground: " + "; ".join(lies) + ".")
        lets = [f"program {k}: {coin(n)} {t}" for k, v in p.lets.items() for t, n in v.items()]
        if lets:
            L.append("You let take each day: " + "; ".join(lets) + ".")
        return "\n".join(L)
