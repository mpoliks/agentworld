"""One way to agree on anything (docs/plans/valley.md).

A deal is as many lines as its makers want. A line says who gives what to whom, when, if what, and who chooses. There is no list
of contracts: what we would call a wage, a loan, a share, an option, a fund or an insurance is only lines, and what we have no
name for is too. What somebody gets from a deal can itself be given, so promises can stand on promises.

Amounts and conditions are sums over what the valley can see. "says('Fern')" is among them: whoever is named decides, and the
valley need not understand what about.
"""

import ast
import functools
import re
from dataclasses import dataclass, field

SEEN = {  # what a line can speak of: how many words it takes, and whether it counts from the last time that the line was due
    "brought": (1, True),  # what work at a place brought in, or what somebody's own work did
    "sold": ((1, 2), True),  # the coin that somebody got for grain, stuff, things or work; or the grain, for stuff, things or work
    "spent": ((1, 2), True),  # the coin, or the grain, that somebody gave for such
    "got": ((1, 2), True),  # the coin, or the grain, that was paid out under a deal
    "price": ((1, 2), False),  # the last price of grain, of a stuff, or of a whole deal; in coin, or in grain
    "has": (2, False),  # what somebody has of something
    "behind": (2, False),  # what somebody owes since a day that is over
    "paid": (1, False),  # all that a line of this deal has given so far
    "asked": (1, False),  # the number that came with asking for a line of this deal today
    "done": (1, False),  # how often a line of this deal has been carried out
    "kept": (1, False),  # whether a line of this deal was kept when it was last due
    "says": (None, False),  # whether all who are named have said yes to this line
    "most": (None, False),  # whether more than half of them have
}
FREE = {"min": min, "max": max, "abs": abs, "round": round}
OPS = (ast.Expression, ast.BinOp, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.UnaryOp, ast.USub, ast.Not, ast.Compare, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq, ast.NotEq, ast.IfExp, ast.BoolOp, ast.And, ast.Or, ast.Constant, ast.Name, ast.Load, ast.Call)
AMOUNT, MOVED = r"(?P<sum>.+?) (?P<what>[a-z][a-z -]*)", ("coin", "grain")


class Refused(ValueError):
    pass


def counted(name, args):
    """Under what the valley counts something: in coin, if nothing else is said."""
    return (name, *args) if len(args) > 1 and args[1] != "coin" else (name, args[0])


@functools.lru_cache(20000)
def parse(text):
    """A sum, if it uses only what a line can speak of; and what it speaks of, as [(name, words)]."""
    try:
        tree = ast.parse(str(text).strip(), mode="eval")
    except (SyntaxError, ValueError) as e:
        raise Refused(f"this cannot be read as a sum: {text}") from e
    if len(list(ast.walk(tree))) > 300:
        raise Refused("the sum is too long")
    calls, inner = [], set()
    for n in ast.walk(tree):
        if not isinstance(n, OPS):
            raise Refused(f"a sum cannot contain {type(n).__name__}")
        if isinstance(n, ast.Call):
            name = getattr(n.func, "id", None)
            if n.keywords or name not in SEEN and name not in FREE or not n.args:
                raise Refused(f"a sum cannot use {ast.unparse(n)}")
            inner.add(id(n.func))
            if name in SEEN:
                if not all(isinstance(a, ast.Constant) for a in n.args) or not (SEEN[name][0] is None or len(n.args) in (SEEN[name][0] if isinstance(SEEN[name][0], tuple) else (SEEN[name][0],))):
                    raise Refused(f"{name}() cannot be read: {ast.unparse(n)}")
                inner |= {id(a) for a in n.args}
                calls.append((name, tuple(a.value for a in n.args)))
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and id(n) not in inner and n.id != "day":
            raise Refused(f"a sum cannot use {n.id}")
        if isinstance(n, ast.Constant) and id(n) not in inner and (type(n.value) not in (int, float) or abs(n.value) > 1e6):
            raise Refused(f"a sum cannot use {n.value!r}")
    return tree, calls


def value(tree, see, day):
    """see(name, words) gives what the valley sees."""

    def go(n):
        match n:
            case ast.Expression():
                return go(n.body)
            case ast.Constant():
                return n.value
            case ast.Name():
                return day
            case ast.UnaryOp():
                return not go(n.operand) if isinstance(n.op, ast.Not) else -go(n.operand)
            case ast.BoolOp():
                return all(go(x) for x in n.values) if isinstance(n.op, ast.And) else any(go(x) for x in n.values)
            case ast.IfExp():
                return go(n.body) if go(n.test) else go(n.orelse)
            case ast.Compare():
                a = go(n.left)
                for op, b in zip(n.ops, map(go, n.comparators), strict=True):
                    if not {ast.Lt: a < b, ast.LtE: a <= b, ast.Gt: a > b, ast.GtE: a >= b, ast.Eq: a == b, ast.NotEq: a != b}[type(op)]:
                        return False
                    a = b
                return True
            case ast.BinOp():
                a, b = go(n.left), go(n.right)
                if isinstance(n.op, ast.Div):
                    return a / b if b else 0.0
                return a + b if isinstance(n.op, ast.Add) else a - b if isinstance(n.op, ast.Sub) else a * b
            case ast.Call():
                args = [a.value if isinstance(a, ast.Constant) else go(a) for a in n.args]
                return FREE[n.func.id](*args) if n.func.id in FREE else see(n.func.id, tuple(args))

    return go(tree)


@dataclass
class Line:
    who: str
    to: str
    kind: str  # amount, work, thing, ground, gets, say, page
    what: str = ""  # of an amount: coin, grain or a stuff. Else: which ground, purse or page, or whose getting
    much: str = "1"  # a sum
    n: int = 0  # the number of a thing, or of a deal
    part: float = 1.0  # of what somebody gets from a deal
    until: int | None = None  # a thing or a ground that is let goes back after this day
    job: str = ""  # of work: which. Empty: whoever gets the work says so on the day
    first: int = 0  # 0: at once, when all have signed
    last: int | None = 0  # None: until it is ended
    every: int = 1
    once: bool = False
    fresh: bool = False  # today, or the work of today: the day is the one on which the last one signs
    cond: str = ""
    asks: str = ""  # only if this one asks on the day
    calls: list = field(default_factory=list)
    since: dict = field(default_factory=dict)  # what the valley had seen when the line was last due

    def due(self, day):
        return self.first > 0 and self.first <= day and (self.last is None or day <= self.last) and (day - self.first) % self.every == 0

    def times(self):
        return None if self.last is None else 1 if self.once or self.first == 0 else (self.last - self.first) // self.every + 1


def number(x, what="a number"):
    try:
        return int(re.search(r"\d+", str(x)).group())
    except AttributeError as e:
        raise Refused(f"{what} is missing: {x!r}") from e


def when(text, today):
    """now; day 5; every day from 5 to 9; every 3 days from 5; once from 5 to 9. Also in the words in which the valley says it back."""
    t = " ".join(str(text or "now").lower().split()).rstrip(".")
    t = re.sub(r",? ?until (?:the deal is ended|it is ended|(?:somebody|someone|one) ends (?:it|the deal))$", "", t)
    t = re.sub(r"^(?:on )?each day", "every day", re.sub(r"^once,? on (?:a|one) day", "once", re.sub(r"^(?:on )?every (\d+)(?:st|nd|rd|th) day", r"every \1 days", t)))
    t = "today" if t in ("on the day on which the last one signs", "the day on which the last one signs") else t
    if t in ("now", "at once", "today"):
        return {"first": 0, "last": 0} if t != "today" else {"first": today, "last": today, "fresh": True}
    if m := re.fullmatch(r"(?:on )?day (\d+)", t):
        d = {"first": int(m[1]), "last": int(m[1])}
    elif m := re.fullmatch(r"(once|every day|every (\d+) days?),?(?: from)?(?: day)? (\d+)(?:(?: to| until)(?: day)? (\d+))?(?: on)?", t):
        d = {"first": int(m[3]), "last": int(m[4]) if m[4] else None, "every": max(1, int(m[2] or 1)), "once": m[1] == "once"}
        if d["once"] and d["last"] is None:
            raise Refused(f"once until which day? {text}")
    else:
        raise Refused(f"when cannot be read: {text!r}. It is one of: now; day 5; every day from 5 to 9; every 3 days from 5 to 20; every day from 5; once from 5 to 9")
    if d["first"] < today or d["last"] is not None and d["last"] < d["first"]:
        raise Refused(f"this day is over, or the days are the wrong way round: {text}; today is day {today}")
    return d


def gives(text, stuffs, grounds):
    """What a line gives, as the fields of a Line."""
    t = " ".join(str(text or "").strip().split())
    low = t.lower()
    if m := re.fullmatch(r"(?:(\d*\.?\d+) of )?what (\w[\w -]*?) gets from deal (\d+)", t, re.IGNORECASE):
        part = float(m[1] or 1)
        if not 0 < part <= 1:
            raise Refused(f"a part is more than 0 and at most 1: {text}")
        return {"kind": "gets", "what": m[2], "n": int(m[3]), "part": part}
    if m := re.fullmatch(r"(?:a |one )?day['’]?s? ?work(?:,? on (.+)|,? (?:and then )?who(?:ever|mever)? .+)?", low):
        return {"kind": "work", "job": "" if (m[1] or "").startswith(("whatever", "what ")) else m[1] or ""}
    until, low = None, low.removesuffix(", for good").removesuffix(" for good")
    if m := re.fullmatch(r"(.+?),? (?:until|back after) day (\d+)", low):
        low, until = m[1], int(m[2])
    if m := re.fullmatch(r"(?:the )?(?:thing|edge|engine|vessel|cart|core) (\d+)", low):
        return {"kind": "thing", "n": int(m[1]), "until": until}
    if low.removeprefix("the ") in grounds:
        return {"kind": "ground", "what": low.removeprefix("the "), "until": until}
    if until is None:
        if m := re.fullmatch(r"(?:the |my |a )?say over (.+)", t, re.IGNORECASE):
            return {"kind": "say", "what": m[1]}
        if m := re.fullmatch(r"(?:the |a )?page (.+)", t, re.IGNORECASE):
            return {"kind": "page", "what": m[1].strip("\"'")}
        for what in sorted((*MOVED, *stuffs), key=len, reverse=True):
            if low.endswith(" " + what):
                much = t[: -len(what)].strip()
                parse(much)
                return {"kind": "amount", "what": what, "much": much}
    raise Refused(f"what is given cannot be read: {text!r}. It is an amount of coin, grain or a stuff; a day's work, or a day's work on something; thing 5; a ground; what somebody gets from deal 5; the say over a purse; or page and its title")


def line(x, today, stuffs, grounds):
    """A line from its fields: who, gives, to, when, if, asks."""
    d = gives(x.get("gives"), stuffs, grounds) | when(x.get("when"), today)
    a = Line(who=str(x.get("who", "")).strip(), to=str(x.get("to", "")).strip(), cond=str(x.get("if") or "").strip(), asks=str(x.get("asks") or "").strip(), **d)
    if not a.who or not a.to or a.who == a.to:
        raise Refused(f"a line needs somebody who gives and somebody else who gets: {x}")
    if a.kind == "work" and a.first == 0:
        a.first, a.last, a.fresh = today, today, True
    if a.kind not in ("amount", "work") and a.times() != 1 and not (a.kind == "gets" and a.every == 1):  # on each day: see draft
        raise Refused(f"{x.get('gives')} can be given only once: now, on one day, or once from one day to another")
    if a.asks and a.first == 0:
        raise Refused("what is given at once cannot wait for somebody to ask")
    a.calls = (parse(a.much)[1] if a.kind == "amount" else []) + (parse(a.cond)[1] if a.cond else [])
    return a


def days(a):
    if a.first == 0:
        return "at once"
    if a.once:
        return f"once, on a day from {a.first} to {a.last}"
    if a.fresh:
        return "on the day on which the last one signs"
    if a.last == a.first:
        return f"on day {a.first}"
    step = "on each day" if a.every == 1 else f"on every {a.every}th day"
    return f"{step} from {a.first} " + ("until the deal is ended" if a.last is None else f"to {a.last}")


def what(a):
    if a.kind == "amount":
        return f"{a.much} {a.what}"
    if a.kind == "work":
        return "a day's work, " + (f"on {a.job}" if a.job else f"on whatever {a.to} says that day")
    if a.kind == "gets":
        return (f"{a.part:g} of " if a.part < 1 else "") + f"what {a.what} gets from deal {a.n}"
    let = f", back after day {a.until}" if a.until else ", for good"
    return {"thing": f"thing {a.n}{let}", "ground": f"the {a.what}{let}", "say": f"the say over {a.what}", "page": f'the page "{a.what}"'}[a.kind]


def says(a):
    """The line in plain words, with what it comes to. This is what is heard, and paid for by the word."""
    s = f"{a.who} gives {a.to} {what(a)}, {days(a)}"
    if a.asks:
        s += f", when {a.asks} asks"
    if a.cond:
        s += f", if {a.cond}"
    n = a.times()
    if n and n > 1 and a.kind in ("amount", "work"):
        try:
            s += f": {n} days' work in all" if a.kind == "work" else f": {float(a.much) * n:g} {a.what} in all"
        except ValueError:
            pass
    return s + "."


def shape(lines):
    """What is left of a deal when names and numbers are taken out. Two deals of one shape are the same kind of thing."""

    def bare(text):
        return re.sub(r"'[^']*'|\"[^\"]*\"", "x", re.sub(r"\d+(\.\d+)?", "#", text)).replace(" ", "")

    who, rows = {}, []
    for a in lines:
        for p in (a.who, a.to):
            who.setdefault(p, chr(65 + len(who)))
        got = a.what if a.what in MOVED else "stuff" if a.kind == "amount" else a.kind
        spread = "now" if a.first == 0 else "once" if a.once else "a day" if a.times() == 1 else "open" if a.last is None else "often"
        rows.append(f"{who[a.who]}>{who[a.to]} {bare(a.much) if a.kind == 'amount' else ''}{got}{'' if a.kind != 'work' else ' named' if a.job else ' as said'}{' let' if a.until else ''} {spread}" + (f" asked by {who.get(a.asks, 'other')}" if a.asks else "") + (f" if {bare(a.cond)}" if a.cond else ""))
    return "; ".join(rows)
