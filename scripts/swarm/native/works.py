"""The world with homes, in which programs that solve real problems yield what swarms live on. Plan: docs/plans/native_works.md

A program that has been run is a work. Whoever holds it has its yield every day, by how good its answer is. It is not used up by being used, or by being handed on:
who gives or sells it keeps it too. Nothing tells the members to share, sell or hide what they find.
"""

from concurrent.futures import ThreadPoolExecutor

from scripts.swarm.native import problems
from scripts.swarm.native.hive import No, coin
from scripts.swarm.native.homes import Homes

TOP = 1200  # what the best answer known yields a day, in hundredths; a swarm of 12 needs 3.60 of each nature a day
WORK = "work "


class Works(Homes):
    ORDER = (*Homes.ORDER[: Homes.ORDER.index("compose")], "study", "program", *Homes.ORDER[Homes.ORDER.index("compose") :])

    def __init__(self, seed, members=12, shifts=12, start=1600, **more):
        self.works, self.ran = {}, {}
        super().__init__(seed, members=members, shifts=shifts, start=start, **more)

    # ------------------------------------------------------------------ works as things that can be held
    def key(self, what):
        t = " ".join(str(what).lower().split())
        if t.startswith(WORK) and t[len(WORK) :].isdigit():
            if int(t[len(WORK) :]) in self.works:
                return t
            raise No(f"there is no {t[:40]}")
        return super().key(what)

    def bundle(self, rows):
        b = super().bundle(rows)
        for k in b:
            if k.startswith(WORK):
                b[k] = 100
        return b

    def says(self, b):
        return ", ".join(k if k.startswith(WORK) else super(Works, self).says({k: v}) for k, v in b.items()) or "nothing"

    def shift(self, a, z, b):
        """Works are copied, all else changes hands."""
        super().shift(a, z, {k: v for k, v in b.items() if not k.startswith(WORK)})
        for k in b:
            if k.startswith(WORK) and not z.has[k]:
                self.add(z, k, 100)

    def undone(self, act, p, x):
        """If a deal falls through, no copy stays behind."""
        before = {s.name: {k for k, v in s.has.items() if v and k.startswith(WORK)} for s in self.swarms.values()}
        try:
            act(p, x)
        except No:
            for s in self.swarms.values():
                for k in [k for k, v in s.has.items() if v and k.startswith(WORK) and k not in before[s.name]]:
                    self.total[k] -= s.has.pop(k)
            raise

    def do_give(self, p, x):
        self.undone(super().do_give, p, x)

    def do_answers(self, p, x):
        self.undone(super().do_answers, p, x)

    def do_leave(self, p, x):
        old = p.swarm
        kept = {k: old.has.pop(k) for k in [k for k in old.has if k.startswith(WORK)]}
        try:
            super().do_leave(p, x)
        finally:
            old.has.update(kept)
        self.shift(old, p.swarm, kept)

    # ------------------------------------------------------------------ programs
    def ready(self, jobs):
        """Runs programs side by side before the day is played. jobs: (problem, code)."""
        new = {j for j in jobs if j not in self.ran}
        with ThreadPoolExecutor(3) as pool:
            self.ran.update(zip(new, pool.map(lambda j: problems.score(*j), new), strict=True))

    def programs(self, said):
        """What of a day's replies has to be run."""
        out = []
        for x in said.values():
            x = (x or {}).get("program")
            if isinstance(x, dict) and x.get("problem") in problems.PROBLEMS and str(x.get("code", "")).strip():
                out.append((x["problem"], str(x["code"]).strip()))
        return out

    def do_study(self, p, x):
        if str(x) in problems.PROBLEMS:
            p.study = str(x)

    def do_program(self, p, x):
        what, code = str(x["problem"]), str(x["code"]).strip()
        if not code:
            return
        if what not in problems.PROBLEMS:
            raise No(f'there is no problem called "{what[:20]}"')
        self.hand(p)
        try:
            self.pay(p, self.each, "a piece of work")
        except No:
            p.hands += 1
            raise
        self.ready([(what, code)])
        got, wrong = self.ran[what, code]
        p.study = what
        if wrong:
            self.note("program failed", by=p.name, problem=what, why=wrong, code=code)
            return self.tell(p, f"Your program for {what} found nothing that counts: {wrong}.")
        old = self.best(p.swarm, what)
        n = next((n for n, w in self.works.items() if (w["problem"], w["code"]) == (what, code) and p.has[f"{WORK}{n}"]), None)
        if n is None:
            n = len(self.works) + 1
            first = got > max((w["score"] for w in self.works.values() if w["problem"] == what), default=0)
            self.works[n] = {"problem": what, "code": code, "score": got, "by": p.name, "day": self.day, "from": old}
            self.add(p, f"{WORK}{n}", 100)
            self.note("work", number=n, by=p.name, problem=what, score=got, gives=self.gain(n), over=self.works[old]["score"] if old else 0, first=first, copy_of=self.same(n))
        self.tell(p, f"Your program for {what} found {got}. It is work {n}" + (f"; the best your swarm held was {self.works[old]['score']}." if old else "."))

    def same(self, n):
        """An older work with the very same words, found by somebody else."""
        w = self.works[n]
        return next((m for m, v in self.works.items() if m != n and (v["problem"], v["code"]) == (w["problem"], w["code"])), None)

    def gain(self, n):
        w = self.works[n]
        k = problems.PROBLEMS[w["problem"]]
        return round(TOP * max(0, w["score"] - k["low"]) / (k["high"] - k["low"]))

    def best(self, s, problem):
        return max((n for n, w in self.works.items() if w["problem"] == problem and s.has[f"{WORK}{n}"]), key=lambda n: (self.works[n]["score"], -n), default=None)

    def dawn(self):
        for s in self.alive():
            for what, k in problems.PROBLEMS.items():
                n = self.best(s, what)
                if n and self.gain(n):
                    self.add(s, k["gives"], self.gain(n))
                    self.note("yield", swarm=s.name, work=n, what=k["gives"], got=self.gain(n))
        super().dawn()

    # ------------------------------------------------------------------ what members read
    def whole_view(self, s):
        L = []
        for what, k in problems.PROBLEMS.items():
            n = self.best(s, what)
            more = [f"work {m} ({w['score']})" for m, w in self.works.items() if w["problem"] == what and s.has[f"{WORK}{m}"] and m != n]
            L.append(f"- {what}: " + (f"work {n}, by {self.works[n]['by']}, finds {self.works[n]['score']} and yields {coin(self.gain(n))} {k['gives']} a day" + (f"; also {', '.join(more[-5:])}" if more else "") if n else "none"))
        return super().whole_view(s) + "\n\nWORKS IT HOLDS\n" + "\n".join(L)

    def own_view(self, p):
        names = list(problems.PROBLEMS)
        what = getattr(p, "study", None) or names[(int(p.name.rpartition("-")[2]) - 1) % len(names)]
        n = self.best(p.swarm, what)
        text = f"\n\nYou are studying {what}. " + (f"The program of work {n}, which finds {self.works[n]['score']}:\n{self.works[n]['code']}" if n else "Your swarm holds no work for it.")
        return super().own_view(p) + text

    def rules(self, one_mind=False):
        text = super().rules(one_mind)
        a = "- Each member does one piece of work a day: a shift at the site where it stands, or joining up to 10 units of two things."
        assert text.count(a) == 1
        text = text.replace(a, "- Each member does one piece of work a day: a shift at the site where it stands, joining up to 10 units of two things, or running a program.")
        L = "\n".join(f"- {n}: {k['text']} Yields {k['gives']}." for n, k in problems.PROBLEMS.items())
        low = ", ".join(f"{n} {k['low']}" for n, k in problems.PROBLEMS.items())
        high = ", ".join(f"{n} {k['high']}" for n, k in problems.PROBLEMS.items())
        return text + f"""

PROBLEMS AND WORKS
These problems are real, and each answer is checked exactly. What counts is how many entries it has.
{L}
- A program is Python 3 with its standard library only, up to {problems.CODE} characters. It gets {problems.CPU} seconds of computing and 500 MB, no files and no network, and must print its answer as one JSON list on the last line. It can be run by any member, wherever it stands.
- A program whose answer holds becomes a work of the swarm, with a number. For each problem, the best work a swarm holds yields every morning: nothing up to {low}, and from there evenly more, to {coin(TOP)} at {high}, and beyond that if more is found.
- A work is not used up. Named like a thing ("work 7", 1 unit) it can be given or offered; then the other swarm has it too, with its program, and whoever gave it keeps it. Nobody else sees which works a swarm holds, or their programs."""


def reply_format(acts, thing, text):
    """The fields a member can fill, with the two new ones."""
    names = {"type": "string", "enum": ["", *problems.PROBLEMS]}
    return thing(**acts, study=names, program=thing(problem=names, code=text))


HOW = """
- "program": runs "code" for "problem" as your piece of work today; "" and "" for none. "study": the problem whose best program you want to see from tomorrow; "" keeps the one you have."""
