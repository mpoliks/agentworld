"""Orders for a body: a short list of steps in plain words, which it goes through again and again, hour by hour.

    go to 5 7; work until 12 copper; go to program 4; give all copper to program 4

read() turns the words into steps, and says which step it does not understand. What the steps do is in crews.py.
"""

import re

from scripts.swarm.native.sandbox import E, No

MOST_STEPS, MOST_TEXT = 20, 1200
NUMBER = r"(\d+(?:\.\d+)?)"
WORKING = r"(?:work|dig|gather|mine|collect|harvest|burn|smelt|pump)"
VERBS = r"(?:go|move|walk|return|work|dig|gather|mine|take|fetch|give|put|drop|build|fit|mend|repair|wait|stop|if|repeat)"
STEPS = (
    '"go to 5 7", or to a being or a program by name; "work" for an hour at what the body does best where it stands, "work 6 hours", or "work until 12 copper", when it holds that much; '
    '"take 5 energy from program 3", or from "ground"; "give 5 energy to Usk", to a program, to "ground", or to "giver", which is whoever last put something into it; '
    '"build 6 iron, 4 stone into program 3", or "into new like program 3", which makes another such machine, with the same orders; "wait 3 hours", "wait until 5 energy", when it holds that much, '
    'or "wait until given 3 copper"; "if energy < 2: " before a step, which is then left out unless it is so (also ">", and "program 3 energy" or "here copper" for what another machine or the place holds); '
    '"stop", to stand still from then on. "all" can stand for a number'
)


class Words:
    """What the words mean in a world: which things and who there are."""

    def __init__(self, w, p):
        self.w, self.p = w, p

    def thing(self, t):
        return self.w.key(re.sub(r"^(?:of|units? of|units?)\s+", "", t.strip()))

    def who(self, t):
        """The name of a being or a program, or "ground" or "giver"."""
        t = re.sub(r"^(?:the|machine at)\s+", "", " ".join(t.split()).strip(" .\"'"), flags=re.IGNORECASE)
        low = t.lower()
        if low in ("ground", "giver"):
            return low
        if low in ("me", "myself", "self"):
            return self.p.name
        m = re.fullmatch(r"relay\s*#?\s*(\d+)", low)
        if m:
            r = getattr(self.w, "relays", {}).get(int(m[1]))
            if not r:
                raise No(f"there is no relay {m[1]}")
            return r.name
        m = re.fullmatch(r"(?:program|machine|no\.?|#)\s*(\d+)", low)
        if m:
            z = self.w.programs.get(int(m[1]))
            if not z or z.gone:
                raise No(f"there is no program {m[1]}")
            return z.name
        for k, q in self.w.people.items():
            if k.lower() == low:
                return k if not q.gone else self.nobody(t)
        return self.nobody(t)

    def nobody(self, t):
        raise No(f'there is nobody and nothing called "{t[:30]}"')

    def amount(self, t):
        """ "5 energy", "all copper", "copper" or "all": the number in hundredths, None for all, and the thing, None for everything."""
        t = t.strip().lower()
        m = re.fullmatch(rf"(?:{NUMBER}|(all|everything|any))?\s*(?:(?:units?|of|the|its)\s+)*(.*)", t)
        what = m[3].strip()
        return round(float(m[1]) * 100) if m[1] else None, self.thing(what) if what else None

    def parts(self, t):
        out = {}
        for b in re.split(r",|\+| and ", t):
            if b.strip():
                n, what = self.amount(b)
                if what is None or what == E or what not in self.w.matter:
                    raise No("a machine is built of matter, each with its number, like \"6 iron, 4 stone\"")
                out[what] = n
        if not out:
            raise No("it does not say of what")
        return out

    def holds(self, t):
        """(whose store, thing, "<" or ">", hundredths)"""
        t = " ".join(t.lower().split()).replace("at least ", ">= ").replace("less than ", "< ").replace("more than ", "> ").replace(" is ", " ").replace(" has ", " ").replace(" holds ", " ")
        m = re.fullmatch(rf"(?:(program \d+|machine \d+|here|it|its|own)\s+)?(?:([a-z ]+?)\s*(<=|>=|<|>|=)\s*{NUMBER}|(<=|>=|<|>)?\s*{NUMBER}\s*([a-z ]+))", t)
        if not m:
            raise No(f'"{t[:60]}" says no amount, like "energy < 2"')
        whose = {"here": "here", "it": None, "its": None, "own": None, None: None}.get(m[1], m[1])
        what, sign, n = (m[2], m[3], m[4]) if m[2] else (m[7], m[5] or ">=", m[6])
        return self.who(whose) if whose not in ("here", None) else whose, self.thing(what), "<" if sign.startswith("<") else ">", round(float(n) * 100)

    def step(self, t):
        t = re.sub(r"^\s*(?:step\s*)?\d+\s*[.):]\s*", "", t).strip().rstrip(".").strip()
        low = " ".join(t.lower().split())
        m = re.fullmatch(r"if\s+(.+?)\s*(?::|,|\bthen\b)\s*(.+)", low)
        if m:
            inner = self.step(t[len(t) - len(m[2]) :] if t.lower().endswith(m[2]) else m[2])
            if inner[0] == "if":
                raise No('one "if" for a step is the most')
            return ("if", self.holds(m[1]), inner)
        m = re.fullmatch(r"(?:go|move|walk|return|come)\s+(?:back\s+)?(?:to\s+)?\(?(\d+)[\s,]+(\d+)\)?", low)
        if m:
            at = (int(m[1]), int(m[2]))
            if not all(0 <= v < self.w.size for v in at):
                raise No(f"{at[0]},{at[1]} is outside the world")
            return ("go", at)
        m = re.fullmatch(r"(?:go|move|walk|return|come)\s+(?:back\s+)?(?:to\s+)?(.+)", low)
        if m:
            who = self.who(m[1])
            if who in ("ground", "giver") or who == self.p.name:
                raise No('"go" needs a place, a being or a program')
            return ("go", who)
        m = re.fullmatch(rf"{WORKING}(?:\s+(?!until|till|for)[a-z]+)?\s+(?:until|till)\s+(?:it holds\s+|holding\s+)?(.+)", low)
        if m:
            return ("work", self.holds(m[1]))
        m = re.fullmatch(rf"{WORKING}(?:\s+(?!until|till|for)[a-z]+)?(?:\s+(?:for\s+)?(?:(\d+)|an?)\s*(?:hours?|times?|h)?)?", low)
        if m:
            return ("work", max(1, int(m[1] or 1)))
        m = re.fullmatch(r"(?:take|fetch|pick up|load)\s+(.+?)(?:\s+(?:from|out of|off)\s+(.+))?", low)
        if m:
            return ("take", *self.amount(m[1]), self.who(m[2] or "ground"))
        m = re.fullmatch(r"(?:give|put|drop|hand|unload|bring|leave)\s+(.+?)(?:\s+(?:to|into|in|on|onto)\s+(.+))?", low)
        if m:
            return ("give", *self.amount(m[1]), self.who(m[2] or "ground"))
        m = re.fullmatch(r"(?:build|fit|mend|repair)\s+(.+?)\s+(?:into|on|onto|to|in)\s+(?:(?:a\s+)?new(?:\s+one|\s+machine)?,?\s+like\s+)(.+)", low)
        if m:
            return ("build", self.parts(m[1]), "new", self.who(m[2]))
        m = re.fullmatch(r"(?:build|fit|mend|repair)\s+(.+?)\s+(?:into|on|onto|to|in)\s+(.+)", low)
        if m:
            return ("build", self.parts(m[1]), "old", self.who(m[2]))
        m = re.fullmatch(rf"wait\s+(?:until|till|for)\s+(?:it is\s+|being\s+)?given\s+{NUMBER}\s+(.+)", low)
        if m:
            return ("given", self.thing(m[2]), round(float(m[1]) * 100))
        m = re.fullmatch(r"wait\s+(?:until|till)\s+(?:it holds\s+)?(.+)", low)
        if m:
            return ("wait", self.holds(m[1]))
        m = re.fullmatch(r"(?:wait|rest|stay)(?:\s+(?:for\s+)?(?:(\d+)|an?)\s*(?:hours?|h)?)?", low)
        if m:
            return ("wait", max(1, int(m[1] or 1)))
        if low in ("stop", "halt", "stand still"):
            return ("stop",)
        raise No("it is none of the steps there are")


def read(w, p, text):
    """The steps in the words, for a body p."""
    text = str(text or "").strip()[:MOST_TEXT]
    bits = [b.strip() for b in re.split(rf"[;\n]+|(?:,\s*)?(?:\band\s+)?\bthen\b\s*|,\s*(?=(?:and\s+)?{VERBS}\b)", text) if b.strip(" .,")]
    bits = [b for b in bits if not re.fullmatch(r"(?:and\s+)?(?:repeat|again|loop|start over|start again|go through it again)\.?", b.lower())]
    if not bits:
        raise No("there are no steps")
    if len(bits) > MOST_STEPS:
        raise No(f"{MOST_STEPS} steps are the most")
    words, out = Words(w, p), []
    for i, b in enumerate(bits, 1):
        b = re.sub(r"^and\s+", "", b, flags=re.IGNORECASE)
        try:
            out.append(words.step(b))
        except No as e:
            raise No(f'step {i}, "{b[:60]}", is not understood: {e}') from e
    return out


def told(s):
    """A step in words again."""
    n = lambda k: "all" if k is None else f"{k / 100:g}"
    held = lambda c: f"{c[0] + ' ' if c[0] else ''}{c[1]} {'<' if c[2] == '<' else '>='} {c[3] / 100:g}"
    if s[0] == "go":
        return f"go to {s[1] if isinstance(s[1], str) else f'{s[1][0]} {s[1][1]}'}"
    if s[0] in ("work", "wait"):
        return f"{s[0]} {s[1]} hours" if isinstance(s[1], int) else f"{s[0]} until {held(s[1])}"
    if s[0] in ("take", "give"):
        return f"{s[0]} {n(s[1])}{f' {s[2]}' if s[2] else ''} {'from' if s[0] == 'take' else 'to'} {s[3]}"
    if s[0] == "build":
        return f"build {', '.join(f'{n(k)} {t}' for t, k in s[1].items())} into {'new like ' if s[2] == 'new' else ''}{s[3]}"
    if s[0] == "given":
        return f"wait until given {n(s[2])} {s[1]}"
    if s[0] == "if":
        return f"if {held(s[1])}: {told(s[2])}"
    return s[0]
