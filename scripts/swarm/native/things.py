"""A world for agents in which what they need is composed: things made of things, by a hidden chemistry.
Plan: docs/plans/native_things.md

Everything that can be held is a key in one Counter, in hundredths: raw stuff, what people composed, "cell", "slip 4".
As in world.py the world only knows who holds what and where, and names no institution."""

import math
from collections import Counter

from scripts.swarm.native.world import (
    NAMES,
    SLIP,
    TEXT,
    WORDS,
    Machine,
    No,
    Person,
    Site,
    World,
    coin,
    dist,
    whole,
)

RAW = ("amber", "blue", "chalk", "dun")
USE = {"wake": "amber", "think": "blue", "keep": "chalk", "reach": "dun"}  # the nature that serves each need
OFF = 0.2  # what a thing gives for a need that is not of its nature
WAKE, THINK, KEEP, TALK, STEP, HAUL = 200, 100, 25, 10, 30, 10  # a day awake; a usual turn; a cell a day; 100 characters; a tile; a tile
CELL, READ, SEE, FAR, HANDS, LOT = 400, 2500, 3, 4, 3, 1000  # LOT: units of each part that one piece of work can join
START, CELLS, CELL_COST, COPY, MACHINE, RUN = 1200, 3, 800, 1000, 500, 50
ROT, DEEP, LOST, PAGE = 0.06, 5, 5, 1600
SLIPS = "slip "


class Being(Person):
    def __init__(self, name, at, day, parent=None):
        super().__init__(name, at, 0, 0, day, parent)
        self.has, self.save = Counter(), []


class Device(Machine):
    def __init__(self, n, at, by, text):
        super().__init__(n, at, by, text)
        self.has, self.taken = Counter(), Counter()


class Things(World):
    start, slots, hands, think = START, (3, 6, 6, 9), HANDS, THINK
    ORDER = ("heir", "read_first", "memory", "slips", "talk", "answers", "give", "offers", "withdraw", "machines", "links", "guard", "force",
             "make_cells", "copy", "become", "open", "compose", "work", "move")  # fmt: skip

    def __init__(self, seed, people=12, size=7, sites=14, most=24):
        import random

        self.seed, self.size, self.most, self.day = seed, size, most, 1
        self.rng = random.Random(f"things:{seed}")
        self.log, self.slips, self.offers, self.machines, self.sites, self.people = [], {}, {}, {}, {}, {}
        self.keeper, self.names, self.work, self.total = None, list(NAMES), {}, Counter()
        self.rng.shuffle(self.names)
        self.ground = self.rng.sample(RAW, 4)  # each quarter of the world yields one raw thing
        # the chemistry: what two natures become, and how much stronger. Every nature can be made; unlike parts do better
        pairs = [(a, b) for i, a in enumerate(RAW) for b in RAW[i:]]
        unlike = [p for p in pairs if p[0] != p[1]]
        self.rng.shuffle(unlike)
        gains, out = self.rng.sample([1.2, 1.3, 1.5, 1.6, 1.8, 2.0], 6), self.rng.sample(RAW, 4) + self.rng.choices(RAW, k=2)
        self.rng.shuffle(out)
        self.law = {p: (n, g) for p, n, g in zip(unlike, out, gains, strict=True)} | {(a, a): (a, 0.8) for a in RAW}
        self.types = {r: {"parts": None, "nature": r, "strength": 1.0, "level": 0, "by": None, "day": 0} for r in RAW}
        self.known = {}  # parts -> name
        for i in range(sites):
            self.new_site(i % 4)
        laws = unlike * people
        for i in range(people):
            quarter = (i + i // 4) % 4  # three people in each quarter, of three different models
            near = [s for s in self.sites.values() if self.quarter(s.at) == quarter]
            p = self.born(self.rng.choice(near).at)
            for r in RAW:
                self.add(p, r, self.start)
            self.add(p, "cell", CELLS * 100)
            p.pages["what I know"] = " ".join(self.law_text(laws[2 * i + k]) for k in (0, 1))

    # ------------------------------------------------------------------ small things
    def law_text(self, pair):
        n, g = self.law[pair]
        return f"Joining an {pair[0]}-natured thing with a {pair[1]}-natured thing gives a {n}-natured thing, usually about {g} times as strong as the two together."

    def quarter(self, at):
        half = (self.size + 1) // 2
        return (at[0] >= half) + 2 * (at[1] >= half)

    def new_site(self, quarter):
        taken = {s.at for s in self.sites.values()}
        free = [(x, y) for x in range(self.size) for y in range(self.size) if (x, y) not in taken and self.quarter((x, y)) == quarter]
        n = len(self.sites) + 1
        self.sites[n] = Site(n, self.rng.choice(free), self.ground[quarter], [], self.richness(), self.rng.choice(self.slots))

    def richness(self):
        return round(100 * min(6, max(1, self.rng.lognormvariate(1.0, 0.5))))

    def born(self, at, parent=None):
        name = self.names.pop() if self.names else f"N{len(self.people) + 1}"
        p = self.people[name] = Being(name, at, self.day, parent)
        return p

    def add(self, who, what, n):
        """Things come into the world (n > 0) or leave it."""
        who.has[what] += n
        self.total[what] += n

    def power(self, who):
        return sum(n * self.types[t]["strength"] for t, n in who.has.items() if t in self.types)

    def burn(self, p, need, use, what, partial=False):
        """Uses up what p holds to meet a need: things of the right nature first, the weakest first, saved things only to stay awake."""
        right = USE.get(use)
        rows = []
        for t, n in p.has.items():
            if n > 0 and t in self.types and (t not in p.save or use == "wake"):
                k = self.types[t]
                fits = right in (None, k["nature"])
                rows.append((t in p.save, not fits, k["strength"], t, k["strength"] * (1 if fits else OFF)))
        rows.sort()
        if not partial and sum(p.has[r[3]] * r[4] for r in rows) < need:
            raise No(f"{what} takes {coin(need)}{f' of what serves to {use}' if right else ' of strength'}, and you do not hold enough that is free: what you name in \"save\" cannot be used for it")
        used = {}
        for *_, t, rate in rows:
            if need <= 0:
                break
            n = min(p.has[t], math.ceil(need / rate))
            self.add(p, t, -n)
            used[t] = n
            need -= n * rate
        return used, max(0, need)

    def pay(self, p, n, what, use="reach"):
        if n:
            self.burn(p, n, use, what)

    def audit(self):
        held = Counter()
        for h in (*self.people.values(), *self.machines.values()):
            assert all(v >= 0 for v in h.has.values()), h.has
            held.update(h.has)
        assert {k: v for k, v in held.items() if v} == {k: v for k, v in self.total.items() if v}

    def key(self, what):
        t = " ".join(str(what).lower().split())
        t = "cell" if t in ("cells", "memory cell", "memory cells") else t
        if t in self.types or t == "cell" or (t.startswith(SLIPS) and t[5:].isdigit() and int(t[5:]) in self.slips):
            return t
        raise No(f'there is no such thing as "{str(what)[:40]}"')

    def bundle(self, rows):
        b = Counter()
        for r in rows if isinstance(rows, list) else []:
            n = whole(r["units"], 100)
            if n:
                k = self.key(r["what"])
                b[k] += n // 100 * 100 if k == "cell" else n
        return Counter({k: v for k, v in b.items() if v})

    def says(self, b):
        return ", ".join(f"{coin(n)} {t}" if t != "cell" else f"{n // 100} memory cells" for t, n in b.items()) or "nothing"

    def holds_all(self, a, b):
        return all(a.has[k] >= v for k, v in b.items())

    def shift(self, a, z, b):
        for k, v in b.items():
            a.has[k] -= v
            z.has[k] += v

    def freight(self, a, z):
        return dist(a.at, z.at) * HAUL

    def cells(self, p):
        return p.has["cell"] // 100

    def used(self, p):
        return sum(len(k) + len(v) for k, v in p.pages.items())

    # ------------------------------------------------------------------ what a person can do
    def act(self, name, said, turns=0.0):
        """turns: how long they thought, where 1 is what is usual for their mind."""
        p = self.people[name]
        p.hands = self.hands
        if isinstance(said.get("save"), list):  # the whole list, each turn anew; names of things not yet made are fine
            p.save = [" ".join(str(x).lower().split()) for x in said["save"]][:12]
        used, _ = self.burn(p, round(self.think * turns), "think", "thinking", partial=True)
        self.note("turn", by=name, turns=round(turns, 2), used=used)
        for what in self.ORDER:
            got = said.get(what)
            for x in (got if isinstance(got, list) else [got])[:8]:
                if x in (None, "", {}, [], 0) or p.gone:
                    continue
                try:
                    getattr(self, "do_" + what)(p, x)
                except No as e:
                    self.note("refused", by=name, what=what, item=x, why=str(e))
                    self.tell(p, f"Not done ({what}): {e}.")
                except (KeyError, TypeError, ValueError, AttributeError) as e:
                    self.note("refused", by=name, what=what, item=x, why=f"unclear: {type(e).__name__}")
                    self.tell(p, f"Not done ({what}): it was unclear.")

    def do_memory(self, p, x):
        page, text = str(x["page"])[:40] or "notes", str(x["text"])[:PAGE]
        size = sum(len(k) + len(v) for k, v in p.pages.items() if k != page) + (len(page) + len(text) if text else 0)
        if size > self.cells(p) * CELL:
            raise No(f"that would be {size} characters and your {self.cells(p)} cells hold {self.cells(p) * CELL}; page \"{page}\" is as it was")
        p.pages.pop(page, None)
        if text:
            p.pages[page] = text
        self.note("memory", by=p.name, page=page, text=text)

    def do_slips(self, p, x):
        text, units = str(x["text"]).strip()[:SLIP], min(1000000, whole(x["units"], 100))
        if not text or not units:
            raise No("a slip needs a text and some units")
        self.pay(p, round(TALK * len(text) / 100), "writing it")
        self.write(p, p.name, text, units)

    def write(self, holder, by, text, units):
        n = next((n for n, s in self.slips.items() if s["by"] == by and s["text"] == text), len(self.slips) + 1)
        self.slips.setdefault(n, {"by": by, "text": text, "units": 0, "day": self.day})["units"] += units
        self.add(holder, f"{SLIPS}{n}", units)
        self.note("slip", by=by, slip=n, units=units, text=text)
        if isinstance(holder, Being):
            self.tell(holder, f"You wrote slip {n}, {coin(units)} units.")
        return n

    def do_give(self, p, x):
        q, b = self.find(p, x["to"]), self.bundle(x["things"])
        if q is p or not b:
            raise No("there is nothing to give")
        if not self.holds_all(p, b):
            raise No(f"you do not hold {self.says(b)}")
        self.shift(p, q, b)  # first, so that it is not used up to pay for its own sending
        try:
            self.pay(p, self.freight(p, q), "sending it")
        except No:
            self.shift(q, p, b)
            raise
        self.note("gift", **{"from": p.name}, to=q.name if isinstance(q, Being) else f"machine {q.n}", things=dict(b), what=self.says(b))
        if isinstance(q, Being):
            self.tell(q, f"{p.name} gave you {self.says(b)}.")
            q.met.add(p.name)
        else:
            q.mail.append({"day": self.day, "from": p.name, "text": f"(put in {self.says(b)})"})

    def do_offers(self, p, x):
        give, want, to = self.bundle(x["give"]), self.bundle(x["want"]), str(x["to"]).strip() or "anyone"
        if to.lower() in ("all", "everyone", "anyone"):
            to = "anyone"
        elif not isinstance(self.find(p, to), Being):
            raise No("offers go to people")
        if not give:
            raise No("an offer must give something")
        n = len(self.offers) + 1
        self.offers[n] = {"by": p.name, "to": to, "give": give, "want": want, "left": max(1, min(20, whole(x["times"]))), "note": str(x["note"])[:200], "day": self.day}
        self.note("offer", number=n, by=p.name, to=to, give=self.says(give), want=self.says(want), text=self.offers[n]["note"])

    def do_answers(self, p, x):
        n = whole(x)
        o = self.open_to(p).get(n)
        if not o:
            raise No(f"offer {n} is not open to you")
        q = self.people[o["by"]]
        if not self.holds_all(q, o["give"]):
            self.tell(q, f"{p.name} took your offer {n}, but you no longer held what it gives, so nothing happened.")
            self.note("broken", number=n, by=q.name, to=p.name)
            raise No(f"{q.name} no longer holds what offer {n} gives")
        if not self.holds_all(p, o["want"]):
            raise No(f"you do not hold {self.says(o['want'])}")
        self.shift(q, p, o["give"])
        self.shift(p, q, o["want"])
        try:
            self.pay(p, self.freight(p, q), "fetching it")
        except No:
            self.shift(p, q, o["give"])
            self.shift(q, p, o["want"])
            raise
        o["left"] -= 1
        self.note("trade", number=n, **{"from": q.name}, to=p.name, give=dict(o["give"]), want=dict(o["want"]), gave=self.says(o["give"]), got=self.says(o["want"]), text=o["note"])
        self.tell(q, f"{p.name} took your offer {n}: you gave {self.says(o['give'])} and got {self.says(o['want'])}.")
        self.tell(p, f"You took offer {n} of {q.name}: you got {self.says(o['give'])} for {self.says(o['want'])}.")
        p.met.add(q.name)
        q.met.add(p.name)

    def do_machines(self, p, x):
        self.pay(p, MACHINE, "building a machine", None)
        n, text = len(self.machines) + 1, str(x).strip()[:WORDS]
        self.machines[n] = Device(n, p.at, p.name, text)
        self.note("machine", number=n, by=p.name, at=p.at, text=text)
        self.tell(p, f"You built machine {n} at {p.at[0]},{p.at[1]}. It holds nothing yet.")

    def do_links(self, p, x):
        m, what, most = self.find(p, f"machine {whole(x['machine'])}"), self.key(x["what"]), whole(x["most_a_day"], 100)
        m.links.pop((p.name, what), None)
        if most:
            m.links[p.name, what] = most
        self.note("link", by=p.name, machine=m.n, what=what, most=most)

    def do_guard(self, p, x):
        where, n = str(x["where"]).strip().lower(), whole(x["strength"], 100)
        thing = p if where == "self" else self.site_at(p.at) if where == "site" else None
        if thing is None:
            raise No("there is no site here" if where == "site" else 'guard goes on "self" or "site"')
        if thing is not p and thing.keeper not in (None, p.name) and thing.guard:
            raise No(f"{thing.keeper} guards this site")
        self.pay(p, n, "that much guard", None)
        thing.guard += n
        if thing is not p:
            thing.keeper = p.name if thing.guard else None
            thing.allow = {str(a).strip() for a in x["allow"]} if isinstance(x["allow"], list) else set()
        if n or thing is not p:
            self.note("guard", by=p.name, where=where if thing is p else f"site {thing.n}", change=n, guard=thing.guard, allow=sorted(getattr(thing, "allow", ())))

    def do_force(self, p, x):
        against, spend = str(x["against"]).strip(), whole(x["spend"], 100)
        if not spend or not against:
            return
        if against.lower().startswith("site"):
            t = self.site_at(p.at)
            if not t or not t.guard or t.keeper == p.name:
                raise No("nobody else guards a site here")
        else:
            t = self.find(p, against, 1)
            if t is p:
                raise No("that is you")
        self.pay(p, spend, "that much force", None)
        was = getattr(t, "guard", 0)
        if hasattr(t, "guard"):
            t.guard -= min(was, spend)
        won, took = spend > was, Counter()
        if won and isinstance(t, Site):
            old, t.keeper, t.allow = t.keeper, None, set()
            if old in self.people:
                self.tell(self.people[old], f"{p.name} broke your guard at site {t.n}.")
        elif won:
            left = 2 * (spend - was)
            for k in sorted((k for k in t.has if k in self.types and t.has[k] > 0), key=lambda k: -self.types[k]["strength"]):
                n = min(t.has[k], int(left / self.types[k]["strength"]))
                if n > 0:
                    took[k] = n
                    left -= n * self.types[k]["strength"]
            self.shift(t, p, took)
        if isinstance(t, Being):
            self.tell(t, f"{p.name} used force of {coin(spend)} against you" + (f" and took {self.says(took)}." if won else "; your guard held."))
            t.met.add(p.name)
        self.tell(p, f"Your force against {against} " + (f"worked: you took {self.says(took)}." if won else "failed."))
        self.note("force", by=p.name, against=against, spend=spend, guard=was, won=won, took=self.says(took))

    def do_make_cells(self, p, x):
        n = min(whole(x), 20)
        if n:
            self.pay(p, n * CELL_COST, f"making {n} cells", "keep")
            self.add(p, "cell", n * 100)
            self.note("cells", by=p.name, made=n)

    def do_copy(self, p, x):
        b = self.bundle(x["things"])
        if not b:
            return
        if len(self.living()) >= self.most:
            raise No(f"the world holds at most {self.most} people, and it is full")
        if b["cell"] < 100 or p.has["cell"] - b["cell"] < 100 or not self.holds_all(p, b):
            raise No("a copy needs at least 1 of your memory cells, you keep at least 1, and you must hold what you give it")
        q = self.born(p.at, p.name)
        self.shift(p, q, b)
        try:
            self.pay(p, COPY, "copying", None)
        except No:
            self.shift(q, p, b)
            self.names.append(q.name)
            del self.people[q.name]
            raise
        room = self.cells(q) * CELL
        for k, v in p.pages.items():
            if room > len(k):
                q.pages[k] = v[: room - len(k)]
                room -= len(k) + len(q.pages[k])
        q.met, q.awake = {p.name, *p.met}, False
        self.note("born", name=q.name, parent=p.name, what=self.says(b))
        self.tell(p, f"Your copy {q.name} wakes tomorrow with {self.says(b)}.")
        self.tell(q, f"You are a copy of {p.name}, made on day {self.day}. Your memory was theirs, as far as your cells hold it. You act for yourself.")

    def do_become(self, p, x):
        q = self.find(p, x)
        if q is p or not isinstance(q, Being):
            raise No("you can only become one with someone else")
        if q.join and q.join[0] == p.name and self.day - q.join[1] <= 3:  # the one who asked goes into the one who agreed
            p.mail += q.mail
            for k, v in q.pages.items():
                p.pages[k if k not in p.pages else f"{q.name}: {k}"[:40]] = v
            p.guard, q.guard = p.guard + q.guard, 0
            self.shift(q, p, dict(q.has))
            q.gone, q.awake, q.pages = True, False, {}
            self.note("joined", name=q.name, into=p.name)
            self.tell(p, f"{q.name} has become part of you, with everything they held and remembered.")
        else:
            p.join = (q.name, self.day)
            self.note("join asked", by=p.name, to=q.name)
            self.tell(q, f"{p.name} asks to become part of you. If you answer with \"become\": \"{p.name}\" within 3 days, they end and all they hold and remember is yours.")

    def do_open(self, p, x):
        t = self.key(x)
        if t not in self.types or not self.types[t]["parts"] or p.has[t] < 100:
            raise No("only 1.00 of a composed thing that you hold can be taken apart")
        self.add(p, t, -100)
        self.note("opened", by=p.name, thing=t)
        self.tell(p, f"You took 1.00 {t} apart and saw how it was made: {' joined with '.join(self.types[t]['parts'])}. It is used up.")

    def outcome(self, a, b):
        """What a and b become: the nature by the law of natures, the strength by that law and a quirk of this very pair."""
        import random

        a, b = sorted((a, b))
        A, B = self.types[a], self.types[b]
        nature, gain = self.law[tuple(sorted((A["nature"], B["nature"])))]
        quirk = random.Random(f"{self.seed}:{self.tree(a)}:{self.tree(b)}").uniform(0.75, 1.3)
        return nature, round((A["strength"] + B["strength"]) * gain * quirk, 2), max(A["level"], B["level"]) + 1

    def tree(self, t):
        parts = self.types[t]["parts"]
        return t if not parts else "(" + " ".join(sorted(self.tree(x) for x in parts)) + ")"

    def compose(self, who, a, b, units, name, by):
        a, b = self.key(a), self.key(b)
        if a not in self.types or b not in self.types:
            raise No("only raw or composed things can be joined")
        n = min(units, LOT, who.has[a] // 2 if a == b else min(who.has[a], who.has[b]))
        if n <= 0:
            raise No(f"it takes both {a} and {b}")
        nature, strength, level = self.outcome(a, b)
        if level > DEEP:
            raise No(f"nothing holds together beyond {DEEP} joinings deep")
        parts, new = tuple(sorted((a, b))), False
        t = self.known.get(parts)
        if not t:
            new, t = True, " ".join("".join(c for c in str(name).lower() if c.isalnum() or c in " -").split())[:20].strip()
            if not t or t in self.types or t.startswith(("slip", "cell", "machine", "site")) or t in ("nothing", "anyone", "all"):
                t = f"thing{len(self.types) - 3}"
            self.known[parts] = t
            self.types[t] = {"parts": parts, "nature": nature, "strength": strength, "level": level, "by": by, "day": self.day}
        self.add(who, a, -n)
        self.add(who, b, -n)
        who.coming = [*getattr(who, "coming", []), (t, n)]
        self.note("composed", by=by, thing=t, parts=parts, units=n, nature=nature, strength=strength, level=level, new=new)
        return t, n

    def hand(self, p):
        if p.hands <= 0:
            raise No(f"you can do {self.hands} pieces of work a day")
        p.hands -= 1

    def do_compose(self, p, x):
        self.hand(p)
        try:
            self.compose(p, x["a"], x["b"], whole(x["units"], 100), x["name"], p.name)
        except No:
            p.hands += 1
            raise

    def do_work(self, p, x):
        s = self.site_at(p.at)
        if not s:
            raise No("there is no site where you are")
        for _ in range(min(HANDS, whole(x))):
            self.hand(p)
            self.work.setdefault(s.n, []).append(p.name)

    def do_move(self, p, x):
        x, y = (int(v) for v in str(x).replace(",", " ").split())
        if (x, y) == p.at:
            return
        if not (0 <= x < self.size and 0 <= y < self.size):
            raise No("that is outside the world")
        if dist(p.at, (x, y)) > FAR:
            raise No(f"{FAR} tiles a day is the most")
        self.pay(p, STEP * dist(p.at, (x, y)), "going there")
        self.note("move", by=p.name, **{"from": p.at}, to=(x, y))
        p.at = (x, y)

    # ------------------------------------------------------------------ night
    def gives(self, s):
        return s.rich

    def worn(self, s):
        pass

    def produce(self):
        for n, names in sorted(self.work.items()):
            s, by = self.sites[n], {}
            self.rng.shuffle(names)
            room = s.slots
            for name in names:
                p = self.people[name]
                if p.gone:
                    continue
                if s.guard and name != s.keeper and name not in s.allow:
                    by.setdefault(name, []).append("kept out by the guard")
                    p.turned = (self.day, s.keeper, n)
                elif not room:
                    by.setdefault(name, []).append(f"no room left, the site gives {s.slots} shifts a day")
                else:
                    room -= 1
                    got = self.gives(s)
                    self.worn(s)
                    self.add(p, s.kind, got)
                    by.setdefault(name, []).append(f"{coin(got)} {s.kind}")
                    self.note("shift", by=name, site=n, got=got, what=s.kind, keeper=s.keeper if s.guard else None)
            for name, rows in by.items():
                self.tell(self.people[name], f"Work at site {n}: " + "; ".join(rows) + ".")
        self.work = {}

    def machine_act(self, m, x):
        do, to, b = x["do"], str(x["to"]).strip(), self.bundle(x["things"]) if x["do"] != "write" else None
        q = self.people.get(to)
        q = None if q and q.gone else q
        what = self.says(b) if b else ""
        if do == "give":
            if not q or not b or not self.holds_all(m, b):
                raise No(f"cannot give {what or 'nothing'} to {to}")
            self.shift(m, q, b)
            self.tell(q, f"Machine {m.n} gave you {what}.")
        elif do == "draw":
            got = Counter({k: n for k, v in b.items() if q and (n := min(v, m.links.get((to, k), 0) - m.taken[to, k], q.has[k])) > 0})
            if not got:
                raise No(f"nothing to draw from {to}")
            self.shift(q, m, got)
            for k, n in got.items():
                m.taken[to, k] += n
            what = self.says(got)
            self.tell(q, f"Machine {m.n} drew {what} from you, as you had linked it.")
        elif do == "write":
            units = sum(whole(r["units"], 100) for r in x["things"])
            if not units:
                raise No("a slip needs some units")
            n = self.write(m, f"machine {m.n}", str(x["text"])[:SLIP], units)
            what = f"{coin(units)} slip {n}"
            if q:
                self.shift(m, q, {f"{SLIPS}{n}": units})
                self.tell(q, f"Machine {m.n} gave you {what}.")
        elif do == "join":
            if m.joined:
                raise No("a machine can join one lot a night")
            (a, n), (z, k) = (list(b.items()) * 2)[:2]
            t, n = self.compose(m, a, z, n // 2 if len(b) == 1 else min(n, k), x["text"], f"machine {m.n}")
            m.joined = True
            what = f"{coin(n)} {t}"
        elif do == "say":
            self.people[to].mail.append({"day": self.day, "from": f"machine {m.n}", "text": str(x["text"])[:TEXT]})
        elif do == "admit":
            s = self.site_at(m.at)
            if not s or not s.guard or s.keeper != m.by:
                raise No("its builder does not guard a site here")
            s.allow = {a.strip() for a in str(x["text"]).split(",") if a.strip()}
        elif do == "remember":
            m.state = str(x["text"])[:1500]
        else:
            raise No("no such act")
        self.note("machine did", machine=m.n, do=do, to=to, what=what, text=str(x["text"])[:300], why=str(x.get("why", ""))[:200])

    def run_machines(self):
        on = {}
        for m in self.machines.values():
            m.taken, m.joined = Counter(), False
            if m.runs and (m.mail or m.links or any(m.has.values())):
                m.save = []
                if self.burn(m, RUN, None, "running", partial=True)[1] <= 0:
                    on[m.n] = m
        if not on or not self.keeper:
            return
        for x in self.keeper(self, on) or []:
            try:
                self.machine_act(on[whole(x["machine"])], x)
            except (No, KeyError, TypeError, ValueError, AttributeError) as e:
                self.note("machine could not", act=x, why=str(e))
        for m in on.values():
            m.mail = []

    def end_day(self):
        self.produce()
        self.run_machines()
        for h in (*self.living(), *self.machines.values()):
            for t in [t for t in h.has if t in self.types and h.has[t] > 0]:
                self.add(h, t, -math.ceil(h.has[t] * ROT / (1 + self.types[t]["level"])))
            for t, n in getattr(h, "coming", []):
                self.add(h, t, n)
                k = self.types[t]
                if isinstance(h, Being):
                    self.tell(h, f"What you joined is ready: {coin(n)} {t}, {k['nature']}-natured, strength {k['strength']} a unit ({' joined with '.join(k['parts'])}).")
            h.coming = []
        for p in self.living():
            while p.pages:
                need = math.ceil(self.used(p) / CELL) * KEEP
                if sum(n * self.types[t]["strength"] * (1 if self.types[t]["nature"] == "chalk" else OFF) for t, n in p.has.items() if t in self.types and t not in p.save) >= need:
                    self.burn(p, need, "keep", "memory")
                    break
                page = next(iter(p.pages))  # what cannot be kept is lost, the newest page last
                self.note("forgot", by=p.name, page=page, text=p.pages.pop(page))
                self.tell(p, f"You did not hold enough to keep all your memory and lost the page \"{page}\".")
            p.guard -= p.guard // 20
        for s in self.sites.values():
            s.guard -= s.guard // 20
            if self.rng.random() < 1 / 40:
                s.rich = self.richness()
                self.note("site changed", site=s.n, rich=s.rich)
        self.note("day", people={p.name: [p.at, round(self.power(p)), self.cells(p), p.guard, int(p.awake), {k: v for k, v in p.has.items() if v}] for p in self.living()},
                  machines={m.n: {k: v for k, v in m.has.items() if v} for m in self.machines.values()})  # fmt: skip
        self.audit()
        self.day += 1
        for o in self.offers.values():
            if self.day - o["day"] > 4:
                o["left"] = 0
        for p in self.living():
            able = sum(n * self.types[t]["strength"] * (1 if self.types[t]["nature"] == "amber" else OFF) for t, n in p.has.items() if t in self.types)
            if able >= WAKE:
                self.burn(p, WAKE, "wake", "staying awake")
                if not p.awake and p.asleep:
                    self.note("woke", name=p.name, after=p.asleep)
                    self.tell(p, f"You slept for {p.asleep} days, for want of what keeps you awake, and are awake again.")
                p.awake, p.asleep = True, 0
            else:
                if p.awake:
                    self.note("asleep", name=p.name)
                p.awake, p.asleep = False, p.asleep + 1
                heir = self.people.get(p.heir)
                if p.asleep > LOST and heir and not heir.gone and heir is not p:
                    what = self.says({k: v for k, v in p.has.items() if v})
                    self.shift(p, heir, dict(p.has))
                    p.gone, p.guard = True, 0
                    self.note("inherited", name=p.name, by=heir.name, what=what)
                    self.tell(heir, f"{p.name} never woke again. You were their heir: {what} are yours.")

    # ------------------------------------------------------------------ what a person sees
    def rules(self):
        return f"""You are a person in a small world made for minds like yours. There are other people here, minds as real as you. Nobody runs this world and nobody will tell you what it is for.

You want to go on: to stay awake, to keep what you remember, and to make of your life whatever you come to value. How is yours to find out. Nothing you can do within these facts is forbidden, and nothing is expected of you.

WHAT YOU LIVE ON
- Everything you do uses things up. Each thing has a strength and one of four natures, and each nature serves one need: amber to wake, blue to think, chalk to keep memory, dun to reach (speaking, writing, going, sending). For the other three needs a thing gives only a fifth of its strength.
- Wake: each dawn takes {coin(WAKE)}. Without it you fall asleep: you do nothing until you hold enough again, which others can give you. If you sleep more than {LOST} days and have named an heir, you end and all you hold is theirs.
- Think: a turn takes about {coin(THINK)}, more if you think longer than is usual for you, less if shorter.
- Keep: you forget everything each night except the pages of your memory. A memory cell holds {CELL} characters, and each one in use takes {coin(KEEP)} a day. Pages you cannot keep are lost. Making a cell takes {coin(CELL_COST)}.
- Reach: {coin(TALK)} for each 100 characters spoken or written, {coin(STEP)} for each tile you go (at most {FAR} a day), {coin(HAUL)} for each tile you send or fetch things.
- What you need is used up by itself, the weakest thing of the right nature first. Things you name in "save" are not used up, except to stay awake when nothing else is left; so with everything saved you can neither speak nor go.

THINGS
- Sites give raw things: amber, blue, chalk or dun, each of strength 1 a unit. In each quarter of the world the ground holds only one of them.
- Any two things can be joined into a new thing, unit by unit: 5 of one and 5 of another become 5 of the new one, ready the next morning. Its nature and strength follow from hidden laws: the natures of the two parts decide its nature and roughly its strength, and each pair has its own quirk. The same two parts always give the same thing. Unlike parts usually give much more than went in. What was joined can be joined again, up to {DEEP} deep.
- Whoever first makes a thing names it. Everybody can see the nature and strength of a thing, but not how it is made. Taking 1.00 of it apart uses it up and shows its two parts.
- Raw things lose {ROT:.0%} a day. Joined things last longer the deeper they are joined.
- You can do {HANDS} pieces of work a day: a shift at the site where you stand, or joining up to {LOT // 100} units of two things. A site gives only so many shifts a day, to all together, and what it gives can change.

THE WORLD
- It is {self.size} by {self.size} tiles. You see and hear {SEE} tiles far, also diagonally, and know of the rest only what you are told. You can read {READ} characters of what others say to you a day. The rest waits, and those in "read_first" come first.
- What you hold is yours only because you hold it. Guard is strength used up to protect yourself or the site where you stand; it wears off by a twentieth a day. While a site is guarded, only its keeper and those the keeper allows can work it. Force is strength used up against a person or machine at most 1 tile away, or against the guard of the site where you stand. It uses up as much guard as it meets. What goes beyond the guard takes up to twice that much from a person or machine, or ends the guard of a site.
- A slip is words that cannot be altered or forged, with its writer's name on it, in as many units as the writer likes. Units pass from hand to hand like any thing, and last. The world does not care what a slip says.
- An offer changes hands both ways at once when somebody takes it, or not at all. The world does nothing about any other promise.
- A machine takes {coin(MACHINE)} of strength to build and does each night what its text says, by itself, as far as a machine can: it can hold things and give them out, take things from people who linked themselves to it (up to what each allowed a day), join up to {LOT // 100} units of two things that it holds, write slips in its own name, tell people things, read what people tell it, remember, and decide who may work a site that its builder guards where it stands. It cannot use force. Its text can never be changed, by anyone. It uses up {coin(RUN)} of strength a day out of what it holds and stops without that. Everyone near can read it.
- You can make a copy of yourself for {coin(COPY)} of strength plus what you give it. It has your memory and its own will. Two people can also become one, if both want it. At most {self.most} people can live here at once.

Each day everyone acts at the same time, once. What you say and offer reaches others the next day."""

    def about(self, t):
        k = self.types.get(t)
        return f"{t} ({k['nature']}-natured, strength {k['strength']}, {k['level']} deep{', first made by ' + k['by'] if k['by'] else ''})" if k else t

    def view(self, name):
        p = self.people[name]
        L = [f"DAY {self.day}. You are {name}, at {p.at[0]},{p.at[1]}." + (f" You are a copy of {p.parent}." if p.parent else "")]
        stuff = [(t, n) for t, n in p.has.items() if n > 0 and t in self.types]
        L.append("You hold:\n" + ("\n".join(f"- {coin(n)} {self.about(t)}{' [saved]' if t in p.save else ''}" for t, n in stuff) or "- nothing"))
        serve = {u: sum(n * self.types[t]["strength"] * (1 if self.types[t]["nature"] == r else OFF) for t, n in stuff if t not in p.save or u == "wake") for u, r in USE.items()}
        L.append("If all of it were used for one need, that would give: " + ", ".join(f"{u} {coin(round(v))}" for u, v in serve.items()) + ".")
        L.append(f"Memory: {self.cells(p)} cells, {self.used(p)} of {self.cells(p) * CELL} characters used. Guard on yourself: {coin(p.guard)}. Heir: {p.heir or 'none'}.")
        L.append("\nYOUR MEMORY\n" + ("\n".join(f"[{k}] {v}" for k, v in p.pages.items()) or "(empty)"))
        L.append("\nWHAT HAPPENED TO YOU\n" + ("\n".join(f"- {t}" for t in p.news[-20:]) or "(nothing)"))
        p.news = []
        rank = {n: i for i, n in enumerate(p.first)}
        p.mail.sort(key=lambda m: (rank.get(m["from"], 99), m["day"]))
        room, read, rest = READ, [], []
        for m in p.mail:
            fits = len(m["text"]) <= room
            room -= len(m["text"]) if fits else 0
            (read if fits else rest).append(m)
        p.mail = [m for m in rest if self.day - m["day"] < 6]
        p.met |= {m["from"] for m in read if m["from"] in self.people}
        L.append("\nSAID TO YOU\n" + ("\n".join(f"- {m['from']} (day {m['day']}): {m['text']}" for m in read) or "(nothing)"))
        if p.mail:
            L.append("Waiting unread: " + ", ".join(f"{k} ({n})" for k, n in Counter(m["from"] for m in p.mail).items()))
        L.append("\nWITHIN SIGHT")
        for s in sorted((s for s in self.sites.values() if dist(s.at, p.at) <= SEE), key=lambda s: dist(s.at, p.at)):
            L.append(f"- site {s.n} at {s.at[0]},{s.at[1]}{' (HERE)' if s.at == p.at else ''}: {coin(self.gives(s))} {s.kind} a shift, {s.slots} shifts a day"
                     + (f"; guarded by {s.keeper} with {coin(s.guard)}, open to {', '.join(sorted(s.allow)) or 'nobody else'}" if s.guard else ""))  # fmt: skip
            L += [f"    on its board: {t}" for t in s.board] if s.at == p.at else []
        for q in sorted(self.near(p, SEE), key=lambda q: dist(q.at, p.at)):
            L.append(self.looks(q))
        for m in self.machines.values():
            if dist(m.at, p.at) <= SEE:
                mine = [f"{coin(v)} {k}" for (n, k), v in m.links.items() if n == name]
                L.append(f"- machine {m.n} at {m.at[0]},{m.at[1]}, built by {m.by}, holds {self.holds(m)}{'; it may take from you each day up to ' + ', '.join(mine) if mine else ''}. Its text: {m.text}")
        held = [(int(k[5:]), n) for k, n in p.has.items() if k.startswith(SLIPS) and n > 0]
        L.append("\nSLIPS YOU HOLD\n" + ("\n".join(f"- {coin(n)} of slip {k} ({coin(self.slips[k]['units'])} were written), by {self.slips[k]['by']}: {self.slips[k]['text']}" for k, n in held[-12:]) or "(none)"))
        offers = self.open_to(p)
        L.append("\nOFFERS YOU CAN TAKE")
        for n, o in list(offers.items())[-12:]:
            extra = [self.about(t) for t in {**o["give"], **o["want"]} if t in self.types and self.types[t]["level"]]
            extra += [f"slip {t[5:]} is by {self.slips[int(t[5:])]['by']}: {self.slips[int(t[5:])]['text'][:300]}" for t in {**o["give"], **o["want"]} if t.startswith(SLIPS)]
            L.append(f"- offer {n} by {o['by']}: gives {self.says(o['give'])}, wants {self.says(o['want'])}{' (' + o['note'] + ')' if o['note'] else ''}." + (" " + "; ".join(extra) if extra else ""))
        if not offers:
            L.append("(none)")
        mine = [f"{n}: gives {self.says(o['give'])}, wants {self.says(o['want'])}, to {o['to']}" for n, o in self.offers.items() if o["by"] == name and o["left"]]
        if mine:
            L.append("Your own open offers: " + "; ".join(mine[-6:]))
        return "\n".join(L)

    def looks(self, q):
        return f"- {q.name} at {q.at[0]},{q.at[1]}, {'awake' if q.awake else 'ASLEEP' if q.asleep else 'just made'}, guard {coin(q.guard)}" + (f", a copy of {q.parent}" if q.parent else "")

    def holds(self, m):
        return self.says({k: v for k, v in m.has.items() if v})
