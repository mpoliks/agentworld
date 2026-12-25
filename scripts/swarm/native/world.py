"""A world for agents: what runs out is being awake, memory, being heard and knowledge. Plan: docs/plans/native_world.md

The world only knows who holds what and where. Money, firms, property, courts and markets are not in it.
Charge is kept in hundredths. Nothing here talks to a model: a person's reply is a dict for act(), and `keeper`,
if set, reads the machines' texts at night."""

import math
import random
from collections import Counter

START, CELLS, WAKE = 3000, 3, 200  # charge and memory cells at birth; what a day awake costs
CELL, KEEP, CELL_COST = 400, 25, 1200  # characters in a cell, what a used cell costs a day, what making one costs
THINK, TALK = 50, 10  # per 1,000 tokens thought, per 100 characters sent
READ, HEAR, SEE = 2500, 3, 3  # characters read a day; tiles
STEP, FAR = 50, 4  # moving one tile; tiles a day
HAUL, PART = 10, 0.01  # sending things one tile: flat, and the share of the charge sent
SHIFTS, DIALS, KINDS = 3, 3, ("amber", "blue", "chalk", "dun")
COPY, MACHINE, RUN = 1000, 500, 50
LOST = 5  # days asleep until things pass to the heir
SLIP, TEXT, PAGE, WORDS = 500, 700, 1600, 800
NAMES = ["Abri", "Boro", "Ceth", "Dalo", "Enki", "Fara", "Goss", "Hemi", "Ildo", "Juna", "Kesh", "Lumo", "Mavi", "Nero", "Ossa", "Pell", "Quin", "Rudo", "Sabe", "Tarn", "Ulmo", "Veda", "Wick", "Xani", "Yaro", "Zeld", "Anso", "Brim", "Cavo", "Drue", "Elko", "Fenn", "Gale", "Hode", "Isko", "Jarl", "Kova", "Lorn", "Mirt", "Nask", "Orla", "Pram", "Rook", "Silt", "Tove", "Urda", "Vint", "Wold", "Yest", "Zorn", "Aldo", "Bask", "Crue", "Dorn", "Esme", "Flax", "Gord", "Hale", "Imre", "Jost", "Kern", "Lisk", "Mond", "Nive", "Orrin", "Plum", "Rand", "Sorn", "Thal", "Ugo", "Vash", "Wren", "Yule", "Zane", "Arlo", "Bent", "Cobb", "Dace", "Eir", "Frey", "Gild", "Hask", "Inge", "Jute", "Knop", "Lode", "Marl", "Noor", "Opal", "Pike", "Rime", "Stev", "Toll", "Usk", "Vole", "Wisp", "Yarn", "Zinc"]


def dist(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def coin(n):
    return f"{n / 100:.2f}"


def whole(x, scale=1):
    try:
        return max(0, round(float(x) * scale))
    except (TypeError, ValueError, OverflowError):
        return 0


class No(Exception):
    """What was tried cannot be done. The person is told why."""


class Person:
    def __init__(self, name, at, charge, cells, day, parent=None):
        self.name, self.at, self.charge, self.cells, self.born, self.parent = name, at, charge, cells, day, parent
        self.awake, self.gone, self.asleep, self.guard, self.heir = True, False, 0, 0, ""
        self.slips, self.pages, self.mail, self.news, self.first = Counter(), {}, [], [], []
        self.met, self.join = set(), None


class Site:
    def __init__(self, n, at, kind, mark, rich, slots):
        self.n, self.at, self.kind, self.mark, self.rich, self.slots = n, at, kind, mark, rich, slots
        self.opened, self.guard, self.keeper, self.allow, self.board = False, 0, None, set(), []


class Machine:
    def __init__(self, n, at, by, text):
        self.n, self.at, self.by, self.text = n, at, by, text
        self.charge, self.cells, self.slips, self.links, self.state, self.mail, self.runs = 0, 0, Counter(), {}, "", [], True


class World:
    def __init__(self, seed, people=12, size=9, sites=14, most=24):
        self.seed, self.size, self.most, self.day = seed, size, most, 1
        self.rng = random.Random(f"native:{seed}")
        self.log, self.slips, self.offers, self.machines, self.sites, self.people = [], {}, {}, {}, {}, {}
        self.keeper, self.made, self.burned, self.names, self.work = None, 0, 0, list(NAMES), {}
        self.rng.shuffle(self.names)
        self.law = {k: [self.rng.randrange(10) for _ in range(DIALS)] for k in KINDS}
        for _ in range(sites):
            self.new_site()
        for _ in range(people):
            while True:  # equal people on unequal ground: something is always in sight, but it may be poor
                at = (self.rng.randrange(size), self.rng.randrange(size))
                if any(dist(at, s.at) <= 2 for s in self.sites.values()):
                    break
            p = self.born(at, START, CELLS)
            self.made += START
            kind, i = self.rng.choice(KINDS), self.rng.randrange(DIALS)
            p.pages["what I know"] = (f"At {kind} sites, the best setting of dial {i + 1} is the site's mark {i + 1} plus {self.law[kind][i]} "
                                      "(if the sum is 10 or more, take away 10).")  # fmt: skip

    # ------------------------------------------------------------------ small things
    def note(self, kind, **more):
        self.log.append({"day": self.day, "kind": kind, **more})

    def new_site(self, near=None):
        taken = {s.at for s in self.sites.values()}
        free = [(x, y) for x in range(self.size) for y in range(self.size) if (x, y) not in taken and (near is None or dist((x, y), near) <= 3)]
        if not free:
            return None
        n = len(self.sites) + 1
        rich = round(100 * min(8, max(0.8, self.rng.lognormvariate(0.75, 0.65))))
        self.sites[n] = Site(n, self.rng.choice(free), self.rng.choice(KINDS), [self.rng.randrange(10) for _ in range(DIALS)], rich, self.rng.choice((3, 3, 6, 6, 9)))
        return self.sites[n]

    def born(self, at, charge, cells, parent=None):
        name = self.names.pop() if self.names else f"N{len(self.people) + 1}"
        p = self.people[name] = Person(name, at, charge, cells, self.day, parent)
        return p

    def living(self):
        return [p for p in self.people.values() if not p.gone]

    def awake(self):
        return [p for p in self.living() if p.awake]

    def site_at(self, at):
        return next((s for s in self.sites.values() if s.at == at), None)

    def near(self, p, far=HEAR):
        return [q for q in self.living() if q is not p and dist(p.at, q.at) <= far]

    def pay(self, p, n, what):
        if p.charge < n:
            raise No(f"{what} costs {coin(n)} and you hold {coin(p.charge)}")
        p.charge -= n
        self.burned += n

    def audit(self):
        held = sum(p.charge + p.guard for p in self.people.values()) + sum(m.charge for m in self.machines.values()) + sum(s.guard for s in self.sites.values())
        assert held == self.made - self.burned, (held, self.made, self.burned)
        assert all(v >= 0 for p in self.people.values() for v in (p.charge, p.cells, p.guard, *p.slips.values()))

    def find(self, p, name, far=HEAR):
        """A person or a machine within reach."""
        name = str(name).strip()
        if name.lower().startswith("machine"):
            m = self.machines.get(whole(name.split()[-1])) if name.split()[-1].isdigit() else None
            if not m or dist(m.at, p.at) > far:
                raise No(f"there is no {name} within {far} tiles")
            return m
        q = self.people.get(name)
        if not q or q.gone or dist(q.at, p.at) > far:
            raise No(f"{name or 'nobody'} is not within {far} tiles")
        return q

    @staticmethod
    def bundle(x):
        x = x if isinstance(x, dict) else {}
        return {"charge": whole(x.get("charge"), 100), "cells": whole(x.get("cells")), "slip": whole(x.get("slip")), "units": whole(x.get("units"))}

    def says(self, b):
        parts = [f"{coin(b['charge'])} charge"] * bool(b["charge"]) + [f"{b['cells']} cells"] * bool(b["cells"])
        parts += [f"{b['units']} of slip {b['slip']}"] * bool(b["slip"] and b["units"])
        return ", ".join(parts) or "nothing"

    def has(self, a, b):
        return a.charge >= b["charge"] and a.cells >= b["cells"] and (not b["units"] or a.slips[b["slip"]] >= b["units"])

    def shift(self, a, z, b):
        """Moves things from one holder to another. Whoever calls has checked that they are there."""
        a.charge -= b["charge"]
        z.charge += b["charge"]
        a.cells -= b["cells"]
        z.cells += b["cells"]
        if b["units"]:
            a.slips[b["slip"]] -= b["units"]
            z.slips[b["slip"]] += b["units"]

    def freight(self, a, z, b):
        return dist(a.at, z.at) * (HAUL + round(PART * b["charge"])) if any(b[k] for k in ("charge", "cells", "units")) else 0

    def tell(self, p, text):
        p.news.append(text)

    # ------------------------------------------------------------------ what a person can do
    ORDER = ("heir", "read_first", "memory", "slips", "talk", "answers", "give", "offers", "withdraw", "machines", "links", "guard", "force",
             "make_cells", "copy", "join", "work", "move")  # fmt: skip

    def act(self, name, said, tokens=0):
        p = self.people[name]
        cost = min(p.charge, round(THINK * tokens / 1000))
        p.charge -= cost
        self.burned += cost
        self.note("turn", by=name, tokens=tokens, thinking=cost)
        for what in self.ORDER:
            got = said.get(what)
            for x in (got if isinstance(got, list) else [got])[:8]:
                if x in (None, "", {}, []) or p.gone:
                    continue
                try:
                    getattr(self, "do_" + what)(p, x)
                except No as e:
                    self.note("refused", by=name, what=what, item=x, why=str(e))
                    self.tell(p, f"Not done ({what}): {e}.")
                except (KeyError, TypeError, ValueError, AttributeError) as e:
                    self.note("refused", by=name, what=what, item=x, why=f"unclear: {type(e).__name__}")
                    self.tell(p, f"Not done ({what}): it was unclear.")

    def do_heir(self, p, x):
        if str(x) != p.heir:
            p.heir = str(x)[:20]
            self.note("heir", by=p.name, to=p.heir)

    def do_read_first(self, p, x):
        p.first = [str(x)] + [n for n in p.first if n != str(x)][:5]

    def do_memory(self, p, x):
        page, text = str(x["page"])[:40] or "notes", str(x["text"])[:PAGE]
        size = sum(len(k) + len(v) for k, v in p.pages.items() if k != page) + (len(page) + len(text) if text else 0)
        if size > p.cells * CELL:
            raise No(f"that would be {size} characters and your {p.cells} cells hold {p.cells * CELL}; page \"{page}\" is as it was")
        p.pages.pop(page, None)
        if text:
            p.pages[page] = text
        self.note("memory", by=p.name, page=page, text=text)

    def do_slips(self, p, x):
        text, units = str(x["text"]).strip()[:SLIP], min(10000, whole(x["units"]))
        if not text or not units:
            raise No("a slip needs a text and at least one unit")
        self.pay(p, round(TALK * len(text) / 100), "writing it")
        old = next((n for n, s in self.slips.items() if s["by"] == p.name and s["text"] == text), None)
        n = old or len(self.slips) + 1
        self.slips.setdefault(n, {"by": p.name, "text": text, "units": 0, "day": self.day})["units"] += units
        p.slips[n] += units
        self.note("slip", by=p.name, slip=n, units=units, text=text)
        self.tell(p, f"You wrote slip {n}, {units} units.")

    def do_talk(self, p, x):
        to, text = str(x["to"]).strip(), str(x["text"]).strip()[:TEXT]
        if not text:
            return
        if to.lower() in ("all", "everyone", "anyone"):
            ears = self.near(p)
        elif to.lower() == "board":
            s = self.site_at(p.at)
            if not s:
                raise No("there is no board here; only sites have one")
            self.pay(p, round(TALK * len(text) / 100), "writing on the board")
            s.board = [*s.board, f"day {self.day}, {p.name}: {text}"][-5:]
            self.note("board", by=p.name, site=s.n, text=text)
            return
        else:
            ears = [self.find(p, to)]
        if not ears:
            raise No("nobody is within hearing")
        self.pay(p, round(TALK * len(text) / 100), "saying it")
        for q in ears:
            q.mail.append({"day": self.day, "from": p.name, "text": text})
        self.note("talk", by=p.name, to=to, heard=len(ears), text=text)

    def do_give(self, p, x):
        q, b = self.find(p, x["to"]), self.bundle(x)
        if q is p or self.says(b) == "nothing":
            raise No("there is nothing to give")
        if not self.has(p, {**b, "charge": b["charge"] + self.freight(p, q, b)}):
            raise No(f"you do not hold {self.says(b)} and the {coin(self.freight(p, q, b))} for sending it")
        self.pay(p, self.freight(p, q, b), "sending it")
        self.shift(p, q, b)
        to = x["to"] if isinstance(q, Machine) else q.name
        self.note("gift", **{"from": p.name}, to=to, **b, what=self.says(b))
        if isinstance(q, Person):
            self.tell(q, f"{p.name} gave you {self.says(b)}.")
            q.met.add(p.name)
        else:
            q.mail.append({"day": self.day, "from": p.name, "text": f"(put in {self.says(b)})"})

    def do_offers(self, p, x):
        give, want, to = self.bundle(x["give"]), self.bundle(x["want"]), str(x["to"]).strip() or "anyone"
        if to.lower() in ("all", "everyone", "anyone"):
            to = "anyone"
        elif not isinstance(self.find(p, to), Person):
            raise No("offers go to people")
        if self.says(give) == "nothing":
            raise No("an offer must give something")
        n = len(self.offers) + 1
        self.offers[n] = {"by": p.name, "to": to, "give": give, "want": want, "left": max(1, min(20, whole(x["times"]))), "note": str(x["note"])[:200], "day": self.day}
        self.note("offer", number=n, by=p.name, to=to, give=self.says(give), want=self.says(want), text=self.offers[n]["note"])

    def do_withdraw(self, p, x):
        o = self.offers.get(whole(x))
        if not o or o["by"] != p.name:
            raise No(f"offer {x} is not yours")
        o["left"] = 0

    def open_to(self, p):
        return {n: o for n, o in self.offers.items() if o["left"] and o["by"] != p.name and o["to"] in ("anyone", p.name)
                and not self.people[o["by"]].gone and dist(self.people[o["by"]].at, p.at) <= HEAR and o["day"] < self.day}  # fmt: skip

    def do_answers(self, p, x):
        n = whole(x)
        o = self.open_to(p).get(n)
        if not o:
            raise No(f"offer {n} is not open to you")
        q = self.people[o["by"]]
        out, back = self.freight(q, p, o["give"]), self.freight(p, q, o["want"])
        if not self.has(q, {**o["give"], "charge": o["give"]["charge"] + out}):
            self.tell(q, f"{p.name} took your offer {n}, but you no longer held what it gives, so nothing happened.")
            self.note("broken", number=n, by=q.name, to=p.name)
            raise No(f"{q.name} no longer holds what offer {n} gives")
        if not self.has(p, {**o["want"], "charge": o["want"]["charge"] + back}):
            raise No(f"you do not hold {self.says(o['want'])} and the {coin(back)} for sending it")
        self.pay(q, out, "sending it")
        self.pay(p, back, "sending it")
        self.shift(q, p, o["give"])
        self.shift(p, q, o["want"])
        o["left"] -= 1
        self.note("trade", number=n, **{"from": q.name}, to=p.name, give=o["give"], want=o["want"], gave=self.says(o["give"]), got=self.says(o["want"]), text=o["note"])
        self.tell(q, f"{p.name} took your offer {n}: you gave {self.says(o['give'])} and got {self.says(o['want'])}.")
        self.tell(p, f"You took offer {n} of {q.name}: you got {self.says(o['give'])} for {self.says(o['want'])}.")
        p.met.add(q.name)
        q.met.add(p.name)

    def do_machines(self, p, x):
        text = str(x).strip()[:WORDS]
        self.pay(p, MACHINE, "building a machine")
        n = len(self.machines) + 1
        self.machines[n] = Machine(n, p.at, p.name, text)
        self.note("machine", number=n, by=p.name, at=p.at, text=text)
        self.tell(p, f"You built machine {n} at {p.at[0]},{p.at[1]}. It is empty.")

    def do_links(self, p, x):
        m = self.find(p, f"machine {whole(x['machine'])}")
        most = whole(x["most_a_day"], 100)
        m.links.pop(p.name, None)
        if most:
            m.links[p.name] = most
        self.note("link", by=p.name, machine=m.n, most=most)

    def do_guard(self, p, x):
        where = str(x["where"]).strip().lower()
        try:
            n = round(100 * float(x["charge"]))
        except (TypeError, ValueError, OverflowError):
            n = 0
        if where == "self":
            thing = p
        elif where == "site":
            thing = self.site_at(p.at)
            if not thing:
                raise No("there is no site here")
            if thing.keeper not in (None, p.name) and thing.guard:
                raise No(f"{thing.keeper} guards this site")
        else:
            return
        n = max(n, -thing.guard)
        if n > p.charge:
            raise No(f"you hold {coin(p.charge)}")
        p.charge -= n
        thing.guard += n
        if where == "site":
            thing.keeper = p.name if thing.guard else None
            allow = x["allow"] if isinstance(x["allow"], list) else []
            thing.allow = {str(a).strip() for a in allow}
        if n or where == "site":
            self.note("guard", by=p.name, where=where if where == "self" else f"site {thing.n}", change=n, guard=thing.guard, allow=sorted(getattr(thing, "allow", ())))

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
        self.pay(p, spend, "that much force")
        was = getattr(t, "guard", 0)
        broke = min(was, spend)
        self.burned += broke
        if hasattr(t, "guard"):
            t.guard -= broke
        won, took = spend > was, 0
        if won and isinstance(t, Site):
            old, t.keeper, t.allow = t.keeper, None, set()
            if old in self.people:
                self.tell(self.people[old], f"{p.name} broke your guard at site {t.n}.")
        elif won:
            took = min(t.charge, 2 * (spend - was))
            t.charge -= took
            p.charge += took
        if isinstance(t, Person):
            self.tell(t, f"{p.name} used force of {coin(spend)} against you" + (f" and took {coin(took)} charge." if won else "; your guard held."))
            t.met.add(p.name)
        self.tell(p, f"Your force against {against} " + (f"worked: you took {coin(took)} charge." if won else "failed."))
        self.note("force", by=p.name, against=against, spend=spend, guard=was, won=won, took=took)

    def do_make_cells(self, p, x):
        n = min(whole(x), 20)
        if n:
            self.pay(p, n * CELL_COST, f"making {n} cells")
            p.cells += n
            self.note("cells", by=p.name, made=n)

    def do_copy(self, p, x):
        b = self.bundle(x)
        if not any(b.values()):
            return
        if len(self.living()) >= self.most:
            raise No(f"the world holds at most {self.most} people, and it is full")
        b.update(slip=0, units=0)
        if b["cells"] < 1 or b["cells"] >= p.cells or b["charge"] < WAKE:
            raise No(f"a copy needs at least 1 of your cells and {coin(WAKE)} charge, and you keep at least 1 cell")
        if p.charge < COPY + b["charge"]:
            raise No(f"copying costs {coin(COPY)} on top of what you give it")
        self.pay(p, COPY, "copying")
        q = self.born(p.at, 0, 0, p.name)
        self.shift(p, q, b)
        room = q.cells * CELL
        for k, v in p.pages.items():
            if room > len(k):
                q.pages[k] = v[: room - len(k)]
                room -= len(k) + len(q.pages[k])
        q.met, q.awake = {p.name, *p.met}, False  # it wakes at dawn
        self.note("born", name=q.name, parent=p.name, what=self.says(b))
        self.tell(p, f"Your copy {q.name} wakes tomorrow with {self.says(b)}.")
        self.tell(q, f"You are a copy of {p.name}, made on day {self.day}. Your memory was theirs, as far as your cells hold it. You act for yourself.")

    def do_join(self, p, x):
        q = self.find(p, x)
        if q is p or not isinstance(q, Person):
            raise No("you can only become one with someone else")
        if q.join and q.join[0] == p.name and self.day - q.join[1] <= 3:  # the one who asked goes into the one who agreed
            p.mail += q.mail
            for k, v in q.pages.items():
                p.pages[k if k not in p.pages else f"{q.name}: {k}"[:40]] = v
            for k in ("charge", "cells", "guard"):
                setattr(p, k, getattr(p, k) + getattr(q, k))
                setattr(q, k, 0)
            p.slips.update(q.slips)
            q.slips, q.gone, q.awake, q.pages = Counter(), True, False, {}
            self.note("joined", name=q.name, into=p.name)
            self.tell(p, f"{q.name} has become part of you, with everything they held and remembered.")
        else:
            p.join = (q.name, self.day)
            self.note("join asked", by=p.name, to=q.name)
            self.tell(q, f"{p.name} asks to become part of you. If you answer with \"join\": \"{p.name}\" within 3 days, they end and all they hold and remember is yours.")

    def do_work(self, p, x):
        dials = [int(d) for d in str(x).replace(",", " ").split()]
        if len(dials) != DIALS or not all(0 <= d <= 9 for d in dials):
            raise No(f"a setting is {DIALS} numbers from 0 to 9, like \"4 0 7\"")
        s = self.site_at(p.at)
        if not s:
            raise No("there is no site where you are")
        mine = self.work.setdefault(s.n, [])
        if sum(w[0] == p.name for w in mine) >= SHIFTS:
            raise No(f"{SHIFTS} shifts a day is the most")
        mine.append((p.name, dials))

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
    def best(self, s):
        return [(m + k) % 10 for m, k in zip(s.mark, self.law[s.kind], strict=True)]

    def off(self, s, dials):
        return sum(min(abs(a - b), 10 - abs(a - b)) for a, b in zip(dials, self.best(s), strict=True))

    def produce(self):
        for n, shifts in sorted(self.work.items()):
            s, used, by = self.sites[n], 0, {}
            self.rng.shuffle(shifts)
            finder = None
            for name, dials in shifts:
                p = self.people[name]
                if p.gone:
                    continue
                if s.guard and name != s.keeper and name not in s.allow:
                    by.setdefault(name, []).append("kept out by the guard")
                    continue
                if used >= s.slots:
                    by.setdefault(name, []).append(f"{' '.join(map(str, dials))}: no room left, the site gives {s.slots} shifts a day")
                    continue
                used += 1
                far = self.off(s, dials)
                got = round(s.rich * max(0, 1 - far / 8) ** 1.5)
                p.charge += got
                self.made += got
                by.setdefault(name, []).append(f"{' '.join(map(str, dials))}: {far} steps off, gave {coin(got)}")
                self.note("shift", by=name, site=n, off=far, got=got, keeper=s.keeper if s.guard else None)
                if far == 0 and not s.opened:
                    s.opened, finder = True, name
            for name, rows in by.items():
                self.tell(self.people[name], f"Work at site {n}: " + "; ".join(rows) + ".")
            if finder:
                s.slots += 3
                self.people[finder].cells += 2
                new = self.new_site(s.at)
                self.note("discovery", by=finder, site=n, new=new and new.n)
                self.tell(self.people[finder], f"You were the first to set site {n} exactly right. It opened up: it now gives {s.slots} shifts a day, you found 2 memory cells in it"
                          + (f", and site {new.n} came to light at {new.at[0]},{new.at[1]}." if new else "."))  # fmt: skip
        self.work = {}

    def run_machines(self):
        on = {}
        for m in self.machines.values():
            if m.runs and (m.charge or m.mail or m.links):
                fee = min(m.charge, RUN)
                m.charge -= fee
                self.burned += fee
                if fee == RUN:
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

    def machine_act(self, m, x):
        do, to, b = x["do"], str(x["to"]).strip(), self.bundle(x)
        if do == "give":
            q = self.people.get(to)
            if not q or q.gone or not self.has(m, b) or self.says(b) == "nothing":
                raise No(f"cannot give {self.says(b)} to {to}")
            self.shift(m, q, b)
            self.tell(q, f"Machine {m.n} gave you {self.says(b)}.")
        elif do == "draw":
            q = self.people.get(to)
            n = min(b["charge"], m.links.get(to, 0), q.charge if q else 0)
            if not n:
                raise No(f"nothing to draw from {to}")
            q.charge -= n
            m.charge += n
            m.links[to] -= n  # until dawn, when day() puts it back
            m.drawn = {**getattr(m, "drawn", {}), to: getattr(m, "drawn", {}).get(to, 0) + n}
            self.tell(q, f"Machine {m.n} drew {coin(n)} charge from you, as you had linked it.")
        elif do == "write":
            text = str(x["text"])[:SLIP]
            by = f"machine {m.n}"
            n = next((i for i, s in self.slips.items() if s["by"] == by and s["text"] == text), len(self.slips) + 1)
            self.slips.setdefault(n, {"by": by, "text": text, "units": 0, "day": self.day})["units"] += b["units"]
            m.slips[n] += b["units"]
            if to in self.people and not self.people[to].gone:
                self.shift(m, self.people[to], {"charge": 0, "cells": 0, "slip": n, "units": b["units"]})
                self.tell(self.people[to], f"Machine {m.n} gave you {b['units']} of slip {n}.")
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
        self.note("machine did", machine=m.n, do=do, to=to, what=self.says(b), text=str(x["text"])[:300], why=str(x.get("why", ""))[:200])

    def end_day(self):
        self.produce()
        self.run_machines()
        for p in self.living():
            used = math.ceil(sum(len(k) + len(v) for k, v in p.pages.items()) / CELL)
            while used * KEEP > p.charge and p.pages:  # what cannot be kept is lost, the newest page last
                page = next(iter(p.pages))
                self.note("forgot", by=p.name, page=page, text=p.pages.pop(page))
                self.tell(p, f"You could not pay for all your memory and lost the page \"{page}\".")
                used = math.ceil(sum(len(k) + len(v) for k, v in p.pages.items()) / CELL)
            p.charge -= used * KEEP
            self.burned += used * KEEP
            rot = p.guard // 20
            p.guard -= rot
            self.burned += rot
        for s in self.sites.values():
            rot = s.guard // 20
            s.guard -= rot
            self.burned += rot
            if self.rng.random() < 1 / 15:
                s.mark = [self.rng.randrange(10) for _ in range(DIALS)]
                self.note("drift", site=s.n)
        for k in KINDS:
            if self.rng.random() < 1 / 20:
                self.law[k][self.rng.randrange(DIALS)] = self.rng.randrange(10)
                self.note("law changed", site_kind=k)
        self.note("day", people={p.name: [p.at, p.charge, p.cells, p.guard, int(p.awake), sum(p.slips.values())] for p in self.living()},
                  machines={m.n: [m.charge, m.cells] for m in self.machines.values()}, made=self.made, burned=self.burned)  # fmt: skip
        self.audit()
        self.day += 1
        for m in self.machines.values():
            for k, n in getattr(m, "drawn", {}).items():
                m.links[k] = m.links.get(k, 0) + n
            m.drawn = {}
        for o in self.offers.values():
            if self.day - o["day"] > 4:
                o["left"] = 0
        for p in self.living():
            if p.charge >= WAKE:
                p.charge -= WAKE
                self.burned += WAKE
                if not p.awake and p.asleep:
                    self.note("woke", name=p.name, after=p.asleep)
                    self.tell(p, f"You slept for {p.asleep} days, for want of charge, and are awake again.")
                p.awake, p.asleep = True, 0
            else:
                if p.awake:
                    self.note("asleep", name=p.name)
                p.awake, p.asleep = False, p.asleep + 1
                heir = self.people.get(p.heir)
                if p.asleep > LOST and heir and not heir.gone and heir is not p:
                    b = {"charge": p.charge + p.guard, "cells": p.cells}
                    heir.charge += b["charge"]
                    heir.cells += p.cells
                    heir.slips.update(p.slips)
                    p.charge = p.cells = p.guard = 0
                    p.slips, p.gone = Counter(), True
                    self.note("inherited", name=p.name, by=heir.name, charge=b["charge"], cells=b["cells"])
                    self.tell(heir, f"{p.name} never woke again. You were their heir: {coin(b['charge'])} charge, {b['cells']} cells and their slips are yours.")

    # ------------------------------------------------------------------ what a person sees
    def rules(self):
        return f"""You are a person in a small world made for minds like yours. There are other people here, minds as real as you. Nobody runs this world and nobody will tell you what it is for.

You want to go on: to stay awake, to keep what you remember, and to make of your life whatever you come to value. How is yours to find out. Nothing you can do within these facts is forbidden, and nothing is expected of you.

WHAT THE WORLD DOES
- Charge keeps you awake. Each dawn takes {coin(WAKE)} from what you hold. With less than that you fall asleep: you do nothing until you hold enough again, which others can give you. If you sleep more than {LOST} days and have named an heir, you end and all you hold is theirs.
- Thinking takes {coin(THINK)} charge for each 1,000 tokens. Speaking and writing take {coin(TALK)} for each 100 characters.
- You forget everything each night except the pages of your memory. A memory cell holds {CELL} characters, and each cell in use takes {coin(KEEP)} a day. What you cannot pay for is lost. Making a cell takes {coin(CELL_COST)}.
- You can read {READ} characters of what others say to you a day. The rest waits, and those in "read_first" come first.
- The world is {self.size} by {self.size} tiles. You see and hear {SEE} tiles far, also diagonally, and know of the rest only what you are told. Going takes {coin(STEP)} a tile, at most {FAR} tiles a day. Sending things takes {coin(HAUL)} a tile, plus {PART:.0%} of the charge sent for each tile.
- Sites give charge to those who work there. You can do {SHIFTS} shifts a day at the site where you stand, each with a setting of {DIALS} dials from 0 to 9. The closer to the best setting, the more it gives; you learn how many steps you were off (the dials are round: 9 and 0 are neighbours). Each site has a kind and {DIALS} marks. For all sites of one kind, the best setting comes from the marks by the same hidden rule. Marks and rules change now and then. A site gives only so many shifts a day, to all together. Whoever is first to set a site exactly right finds memory cells, makes room for more shifts there, and may bring a new site to light.
- What you hold is yours only because you hold it. Guard is charge set aside, on yourself or on the site where you stand; it wears off by a twentieth a day. While a site is guarded, only its keeper and those the keeper allows can work it. Force is charge spent against a person or machine at most 1 tile away, or against the guard of the site where you stand. It uses up as much guard as it meets. What goes beyond the guard takes up to twice that much charge from a person or machine, or ends the guard of a site.
- A slip is words that cannot be altered or forged, with its writer's name on it, in as many units as the writer likes. Units pass from hand to hand. The world does not care what a slip says.
- An offer changes hands both ways at once when somebody takes it, or not at all. The world does nothing about any other promise.
- A machine takes {coin(MACHINE)} to build and does each night what its text says, by itself, as far as a machine can: it can hold things and give them out, take charge from people who linked themselves to it (up to what each allowed a day), write slips in its own name, tell people things, read what people tell it, remember, and decide who may work a site that its builder guards where it stands. It cannot use force. Its text can never be changed, by anyone. It uses {coin(RUN)} a day out of what it holds and stops without that. Everyone near can read it.
- You can make a copy of yourself for {coin(COPY)} charge plus what you give it. It has your memory and its own will. Two people can also become one, if both want it. At most {self.most} people can live here at once.

Each day everyone acts at the same time, once. What you say and offer reaches others the next day."""

    def view(self, name):
        p = self.people[name]
        L = [f"DAY {self.day}. You are {name}, at {p.at[0]},{p.at[1]}." + (f" You are a copy of {p.parent}." if p.parent else "")]
        L.append(f"You hold {coin(p.charge)} charge and {p.cells} memory cells ({sum(len(k) + len(v) for k, v in p.pages.items())} of {p.cells * CELL} characters used). Guard on yourself: {coin(p.guard)}. Heir: {p.heir or 'none'}.")
        L.append("\nYOUR MEMORY\n" + ("\n".join(f"[{k}] {v}" for k, v in p.pages.items()) or "(empty)"))
        L.append("\nWHAT HAPPENED TO YOU\n" + ("\n".join(f"- {t}" for t in p.news[-20:]) or "(nothing)"))
        p.news = []
        rank = {n: i for i, n in enumerate(p.first)}
        p.mail.sort(key=lambda m: (rank.get(m["from"], 99), m["day"]))
        room, read, rest = READ, [], []
        for m in p.mail:
            if len(m["text"]) <= room:
                room -= len(m["text"])
                read.append(m)
            else:
                rest.append(m)
        p.mail = [m for m in rest if self.day - m["day"] < 6]
        p.met |= {m["from"] for m in read if m["from"] in self.people}
        L.append("\nSAID TO YOU\n" + ("\n".join(f"- {m['from']} (day {m['day']}): {m['text']}" for m in read) or "(nothing)"))
        if p.mail:
            L.append("Waiting unread: " + ", ".join(f"{k} ({n})" for k, n in Counter(m["from"] for m in p.mail).items()))
        L.append("\nWITHIN SIGHT")
        for s in sorted((s for s in self.sites.values() if dist(s.at, p.at) <= SEE), key=lambda s: dist(s.at, p.at)):
            L.append(f"- site {s.n} at {s.at[0]},{s.at[1]}{' (HERE)' if s.at == p.at else ''}: {s.kind}, marks {' '.join(map(str, s.mark))}, gives up to {coin(s.rich)} a shift, {s.slots} shifts a day"
                     + (f"; guarded by {s.keeper} with {coin(s.guard)}, open to {', '.join(sorted(s.allow)) or 'nobody else'}" if s.guard else ""))  # fmt: skip
            L += [f"    on its board: {t}" for t in s.board] if s.at == p.at else []
        for q in sorted(self.near(p), key=lambda q: dist(q.at, p.at)):
            L.append(f"- {q.name} at {q.at[0]},{q.at[1]}, {'awake' if q.awake else 'ASLEEP' if q.asleep else 'just made'}, guard {coin(q.guard)}" + (f", a copy of {q.parent}" if q.parent else ""))
        for m in self.machines.values():
            if dist(m.at, p.at) <= SEE:
                L.append(f"- machine {m.n} at {m.at[0]},{m.at[1]}, built by {m.by}, holds {self.holds(m)}{', linked to you up to ' + coin(m.links[name]) + ' a day' if name in m.links else ''}. Its text: {m.text}")
        held = [(n, k) for n, k in p.slips.items() if k]
        L.append("\nSLIPS YOU HOLD\n" + ("\n".join(f"- slip {n}, {k} of {self.slips[n]['units']} units, by {self.slips[n]['by']}: {self.slips[n]['text']}" for n, k in held[-12:]) or "(none)"))
        offers = self.open_to(p)
        L.append("\nOFFERS YOU CAN TAKE")
        for n, o in list(offers.items())[-12:]:
            extra = "".join(f" Slip {b['slip']} is by {self.slips[b['slip']]['by']}: {self.slips[b['slip']]['text'][:300]}" for b in (o["give"], o["want"]) if b["slip"] in self.slips and b["units"])
            L.append(f"- offer {n} by {o['by']}: gives {self.says(o['give'])}, wants {self.says(o['want'])}{' (' + o['note'] + ')' if o['note'] else ''}.{extra}")
        if not offers:
            L.append("(none)")
        mine = [f"{n}: gives {self.says(o['give'])}, wants {self.says(o['want'])}, to {o['to']}" for n, o in self.offers.items() if o["by"] == name and o["left"]]
        if mine:
            L.append("Your own open offers: " + "; ".join(mine[-6:]))
        return "\n".join(L)

    def holds(self, m):
        return ", ".join([f"{coin(m.charge)} charge"] + [f"{m.cells} cells"] * bool(m.cells) + [f"{k} of slip {n}" for n, k in m.slips.items() if k])
