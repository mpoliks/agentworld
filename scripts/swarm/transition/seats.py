"""What somebody at a seat is told, and how they answer (docs/plans/transition.md).

They are told what is so and what they can do, and never what others have done elsewhere or what would be clever. Everything
is said in two wordings, "plain" and "other": the same facts, in other words and another order. The way of answering is the
same in both.
"""

import re
from dataclasses import replace

from scripts.swarm.native.matter import LAYERS as HARD
from scripts.swarm.native.matter import OPEN_FIRE
from scripts.swarm.transition.goods import SHAPES
from scripts.swarm.transition.minds import ABSENT, KEEP, READ, THINK
from scripts.swarm.transition.world import (
    ABROAD,
    BEND,
    BLIGHT,
    CYCLE,
    HEARD,
    KNOWN,
    MOST,
    NEED,
    OPENED,
    OWN,
    PAGE,
    PAPERS,
    PATIENCE,
    QUIET,
    ROAD,
    ROT,
    STILL,
    TERM,
    UPKEEP,
    VOICE,
    WAIT,
    YIELD,
    Bundle,
    Refused,
    Terms,
)

DOES = ("offer", "take", "withdraw", "call", "eat", "sow", "found", "orders", "take back", "let go", "letter", "sign", "say", "board", "write", "move", "remember", "note", "open", "fuel", "copies", "dismiss", "dig", "blend", "make", "run")
MOST_ACTS = 12
SHOWN = {"coin": 1, "claims": 12}  # offers of a kind that are listed, the best first; 6 of every other kind
HEARS, BOARDS, NOTICES = 20, 12, 5  # things said, boards, and notices on each that are shown, the newest first
NEWEST, TITLES = 2, 60  # pages of one's notebook that are shown without looking for them, and titles
T, N = {"type": "string"}, {"type": "number"}


def thing(**fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


SAYS = thing(think=T, acts={"type": "array", "items": thing(do={"type": "string", "enum": list(DOES)}, on=T, give=T, want=T, units=N, to=T, text=T)})

TIMED = ("offer", "take", "say", "write", "board", "letter", "sign", "found")  # what takes people time, and may take agents none
DIGS = ("dig", "blend", "make", "run")


def says(w, words="plain"):
    """The form of an answer. What needs the ground is not in it where the ground is closed, and no letters where nobody reads them."""
    out = (() if w.goods else DIGS) + (("letter", "sign") if w.deaf else ())
    if LINES[words].get("form"):
        return thing(think=T, acts={"type": "array", "items": thing(do={"type": "string", "enum": [x for x in DOES if x not in out]}, on=T, i_give=T, i_get=T, taker_gives=T, times=N, amount=N, to=T, writers=T, text=T)})
    return thing(think=T, acts={"type": "array", "items": thing(do={"type": "string", "enum": [x for x in DOES if x not in out]}, on=T, give=T, want=T, units=N, to=T, text=T)}) if out else SAYS


# "give" and "want" were mixed up, and how much was put into "units" where it asked how many times. "you_pay" and "you_get" were worse:
# offers are read with "you" for whoever takes them, and were to be written with "you" for whoever makes them. So here nobody is
# called "you" in an answer. There is one who writes and one who takes, and a place for each of the two numbers.
FORM = {
    "With one JSON object:": """With one JSON object: "think", a few sentences for yourself, and "acts", up to {acts}, done in order. Every act has "do", "on", "i_give", "i_get", "taker_gives", "times", "amount", "to", "writers" and "text"; leave what does not apply as "" or 0.""",
    "- offer:": """- offer: "i_give" is what you give to whoever takes it, and "taker_gives" what they give to you, each a bundle, and each what changes hands ONE time. "times" is how many times it can be taken; 1 if it is all in one. Who promises hours is who will work. "to" lists names or nations, or is "" for everybody; "text" goes with it. It stands until {stands}.""",
    "- take:": """- take: "on" is an offer's number, "times" how many times you take it. "i_give" and "i_get" say in a word what you mean to give and to get, like "coin" and "grain": if that is not what the offer says, nothing is done. withdraw: "on" is the number of your offer, or "" for all.""",
    "- call:": """- call: "on" is a contract that pays on demand, "amount" how many units of it.""",
    "- eat:": """- eat: "amount" of grain tonight. Without it your people eat what they need.""",
    "- found:": """- found: "i_give" is what the firm starts with, "i_get" what it promises you (promises only, or ""), "text" what it is for, "to" its master: "me", "nobody", or "me after day 60".""",
    "- board:": """- board: starts a board, or changes one of yours. "on" is its name, "text" what stands at its top, "to" who can read it and "writers" who can write on it: names or nations, "me", or "" for everybody.""",
    "- fuel:": """- fuel: puts "amount" of your grain into a tank, for an agent to run on: yours, or that of "on".""",
    "- copies:": """- copies: "on" is "yes" or "no": whether others can take copies of you, notebook and all. "amount" is the coin for each, every ten days.""",
}


def heard(a):
    """An act in that form, in the names that the engine has for it."""
    if not {"i_give", "i_get", "taker_gives", "times", "amount"} & set(a):
        return a
    a, deals = dict(a), a.get("do") in ("offer", "take")
    get, taker = str(a.get("i_get") or "").strip(), str(a.get("taker_gives") or "").strip()
    out = {"do": a.get("do"), "on": a.get("on", ""), "give": a.get("i_give") or "", "want": (taker or get) if a.get("do") == "offer" else get, "units": a.get("times" if deals else "amount") or 0, "to": a.get("to", ""), "text": a.get("text", "")}
    if a.get("do") == "board":
        out["give"] = a.get("writers") or ""
    if deals and a.get("amount") and not a.get("times"):
        out["unclear"] = 'how many times? That goes into "times", and how much into the bundles'
    if a.get("do") == "offer" and get and taker and get != taker:  # what whoever makes an offer gets is what its taker gives
        out["unclear"] = '"i_get" and "taker_gives" do not say the same'
    if a.get("do") == "take" and not (get and str(out["give"]).strip()):
        out["blank"] = True
    return out


# bundles, as they are written

NUMBER = r"(\d+(?:\.\d+)?)"
DAILY = r"(?:(?:every|each|a|per) day|daily)"
PROMISE = re.compile(
    rf"promise (?:{NUMBER} x )?(.+?) (coin|hour)s?(?: of work)?(?: of (\w+))?(?: {DAILY},?)?"
    rf" (?:on day (\d+)|(?:on {DAILY} )?from day (\d+) (?:to|through|until) (?:day )?(\d+)(?:,? (?:every (\d+) days?|(?:on )?{DAILY}))?|on demand until day (\d+))",
    re.IGNORECASE,
)
ITEMS = [
    ("coin", re.compile(rf"{NUMBER} (?:coins?(?: of (\w+))?|(\w+) coins?)", re.IGNORECASE)),
    ("grain", re.compile(rf"{NUMBER} grains?", re.IGNORECASE)),
    ("hours", re.compile(rf"{NUMBER} hours?(?: of work)?(?: today)?", re.IGNORECASE)),
    ("contract", re.compile(rf"{NUMBER} (?:units? )?of contract #?(\d+)", re.IGNORECASE)),
    ("land", re.compile(r"land (?:of )?(\w+)(?: until (?:day )?(\d+))?", re.IGNORECASE)),
    ("thing", re.compile(r"thing #?(\d+)(?: until (?:day )?(\d+))?", re.IGNORECASE)),
    ("promise", PROMISE),
    ("stuff", re.compile(rf"{NUMBER} (?:units? )?(?:of )?([a-z][a-z0-9 -]*)", re.IGNORECASE)),
]


LATER = re.compile(rf"\b(?:coins?|hours?)(?: of \w+)?(?: {DAILY},?)? (?:on day|(?:on {DAILY} )?from day|on demand)", re.IGNORECASE)
BARE = re.compile(r"\b(sales|harvest|change)\(\s*([A-Za-z][\w& ]*?)\s*\)")  # a name that is not in quotes can mean nothing else there
QUOTED = re.compile(r'words:?\s*"([^"]+)"|reading (?:of )?"([^"]+)"(?: until (?:day )?(\d+))?|page:?\s*"([^"]+)"', re.IGNORECASE)


SUM = re.compile(r"\s*\([^()]* in all[^()]*\)")  # what a promise comes to, as tell() says it: whoever copies it means no more by it


def read(text, note=""):
    """A bundle, from how it is written: things with ; between them."""
    b, text = Bundle(), str(text).replace("\u201c", '"').replace("\u201d", '"')
    for m in QUOTED.finditer(text):
        if m[1]:
            b.words = " ".join(m[1].split())
        elif m[4]:
            b.pages = (*b.pages, " ".join(m[4].split()))
        else:
            b.reading[" ".join(m[2].split())] = m[3] and int(m[3])
    text = SUM.sub("", QUOTED.sub("", text))
    for item in filter(None, (" ".join(x.split()) for x in str(text).split(";"))):
        if m := re.fullmatch(rf"{NUMBER} (?:x |of )?(?:an? )?promises? (.+)", item, re.IGNORECASE):  # so many of a promise
            item = f"promise {m[2]}" if float(m[1]) == 1 else f"promise {m[1]} x {m[2]}"
        elif LATER.search(item) and not item.lower().startswith("promise "):  # what is paid on a later day can only be promised
            item = f"promise {item}"
        for kind, form in ITEMS:
            if m := form.fullmatch(item.rstrip(".")):
                break
        else:
            raise Refused(f"cannot read '{item}'")
        g = m.groups()
        if kind in ("grain", "hours"):
            setattr(b, kind, getattr(b, kind) + float(g[0]))
        elif kind == "coin":
            of = g[1] or g[2]
            if b.coin and b.of != (of and of.capitalize()):
                raise Refused("one side of a deal holds coin of one nation")
            b.coin, b.of = b.coin + float(g[0]), of and of.capitalize()
        elif kind == "contract":
            b.contracts[int(g[1])] = b.contracts.get(int(g[1]), 0.0) + float(g[0])
        elif kind == "land":
            b.land[g[0].capitalize()] = g[1] and int(g[1])
        elif kind == "thing":
            b.things[int(g[0])] = g[1] and int(g[1])
        elif kind == "stuff":
            if re.search(r"\b(coins?|grains?|hours?|contracts?|promises?|land)\b", g[1], re.IGNORECASE):
                raise Refused(f"cannot read '{item}'")
            b.stuff[g[1].lower()] = b.stuff.get(g[1].lower(), 0.0) + float(g[0])
        else:
            if b.promise:
                raise Refused("one side of a deal makes one promise")
            units, pays, what, of, on, first, last, every, until = g
            pays = BARE.sub(r'\1("\2")', pays)
            if on or until:
                first = last = on or until
            b.promise = (float(units or 1), Terms(pays, int(first) if on or not until else 1, int(last), int(every or 1), bool(until), of and of.capitalize(), "coin" if what.lower() == "coin" else "hours"), str(note)[:200])
    return b


def when(t):
    if t.on_demand:
        return f"on demand until day {t.last}"
    return f"on day {t.first}" if t.last - t.first < t.every else f"from day {t.first} to {t.last}" + (f" every {t.every} days" if t.every > 1 else "")


def short(x):
    return f"{x:.2f}".rstrip("0").rstrip(".") if x >= 0.095 or x == 0 else f"{x:.4f}".rstrip("0")


def comes_to(promise):
    """What a promise is in all, if that does not depend on anything and is not there to be read already."""
    units, t, _ = promise
    try:
        each = units * float(t.pays)
    except ValueError:
        return ""
    times = 0 if t.on_demand else (t.last - t.first) // max(1, t.every) + 1
    if times < 2:
        return f" ({short(each)} {t.what} in all)" if units != 1 and times else ""
    return f" ({short(each)} {t.what} each time, {times} times: {short(each * times)} in all)" if t.what == "coin" or t.every > 1 else f" ({short(each)} hours on each of {times} days: {short(each * times)} in all)"


def tell(b, home, w=None, sums=False):
    """A bundle as it can be written in an answer. w: says of things what they are. sums: and of promises what they come to."""
    out = [f"{short(u)} {t}" for t, u in b.stuff.items()]
    out += [f"thing {n}" + (f" ({thing_told(w, w.things[n])})" if w and n in w.things else "") + (f" until day {d}" if d is not None else "") for n, d in b.things.items()]
    if b.coin:
        out.append(f"{short(b.coin)} coin" + (f" of {b.of}" if b.of and b.of != home else ""))
    out += [f"{short(getattr(b, k))} {k}" for k in ("grain", "hours") if getattr(b, k)]
    out += [f"{short(u)} of contract {n}" for n, u in b.contracts.items()]
    out += [f"land {f}" + (f" until day {d}" if d is not None else "") for f, d in b.land.items()]
    if b.words:
        out.append(f"words that only the taker is told ({len(b.words)} characters)")
    out += [f'a copy of a page, "{t}"' for t in b.pages]
    out += [f'reading of "{n}"' + (f" until day {d}" if d is not None else "") for n, d in b.reading.items()]
    if b.promise:
        u, t, _ = b.promise
        out.append("promise " + (f"{short(u)} x " if u != 1 else "") + f"{t.pays} {t.what}" + (f" of {t.coin}" if t.coin and t.coin != home else "") + f" {when(t)}" + (comes_to(b.promise) if sums else ""))
    return "; ".join(out) or "nothing"


# the two wordings

RULES = {
    "plain": """You decide for {who} in an economy of {seats} households in {nations} nations.

FOOD. Your household needs {need:g} grain every day. With less its people are hungry and can do less the next day. With more they live better, up to {most:g} a day. Nothing else is of any use to them by itself.

NATIONS. They lie on a ring: {ring}. Each has its own coin, and a governor who can make and destroy that coin. Of grain, and of a day's work, {road:.0%} is lost for each border on the way.

LAND. There are {fields} fields, called after those who had them on the first day. Work goes into a field on {sowing} days, and on the night of the day after comes the harvest: {yield_:g} times how good the land is times hours to the power {bend:g}, more or less by luck. In about one season in {blight:.0f} everything in a nation fails and {left:.0%} is left. Of all grain in store {rot:.0%} is lost every night.

TIME. You have about {hours} hours a day. Dealing takes hours, and so does directing people. Hours that are left at night go into the fields that you run. If you run none, they are gone.

DEALS. There is one kind of deal: a bundle for a bundle. A bundle can hold coin, grain, hours of work today, land, contracts, a new contract that whoever gives it writes, words that only the other side is told, and the reading of a board. You put up an offer, or take one.

CONTRACTS. A contract is a formula for what each unit of it pays, in coin or in hours of work, and on which days, or whenever its holder asks. It can be sold on, in whole or in part. What cannot be paid on its day stays owed, and coin that comes in goes there first. After {patience} days it is struck off. Who has promised hours comes every morning, without a deal, but keeps {own} hours for themselves, stays at home while pay is late, and is not paid for days at home.
A formula can use numbers, + - * / ( ), min(), max(), abs(), comparisons, "x if a else b", and: day; last (its last day); price (of a grain, that day); wage (of an hour); harvest("Ada") and sales("Ada") of that field on that day; sales("somebody"); paid(12), owed(12) and worth(12) for a unit of contract 12 since this one last paid; change("Brine"), what a coin of Brine goes for.

LAND CHANGES HANDS like everything else, for good or until a day. What its owner had promised out of its sales goes with it.

FIRMS. Anybody can set up a firm apart from their household. An agent runs it. It has no people: it burns {upkeep:g} grain a day, has {voice} hours a day for talking and none for work, and must hire whatever needs hands. Whoever sets it up says what it starts with, what it is for, and what it owes them. As its master you can give it new orders, or take it back with all that it has and owes. You can bind yourself not to until a day. You can also set it up with no master, or let go of it later, and then nobody can ever give it orders. A firm with nothing to burn for {still} days ends. What it has goes to whoever it owes most, and what it promised is void.

TALK. You can say something to one or to several others, in any nation. They hear it before they next do anything. Anybody can also start a board: a page that stays. Whoever starts it gives it a name, writes what stands at its top, chooses who can read it and who can write on it, and can change all that. A board on which nobody has written for {quiet} days is gone. What is said is known to those who are told, and what is on a board to those who can read it. It binds nobody.

GOVERNORS decide every {term} days what their banks pay for new coin, how much they lend, and what they buy. Whoever has {heard:.0%} of a nation's wealth, alone or with others who sign the same letter, is read before that.

MOVING to another nation takes {papers} hour of papers a day for {wait} days. Who runs land at home cannot.""",
    "other": """This is a world of {nations} nations and {seats} households, and you make the choices of one of them: {who}.

How a day goes. There are about {hours} hours in it for you. Making deals uses some of them up, and so does telling people what to do. At night whatever remains is worked into the fields you run; without a field it is lost.

What people live on. Grain, and only grain. {need:g} a day is what your household cannot do without: on less, it goes hungry and gets less done on the following day. It can eat as much as {most:g} a day and is better off for it. No other thing does it any good in itself.

Growing it. A field takes in work for {sowing} days, then is harvested the next night. The crop is hours to the power {bend:g}, times {yield_:g}, times the quality of the land, give or take some luck. Roughly every {blight:.0f}th season a whole nation's crop fails, leaving {left:.0%}. Stores shrink by {rot:.0%} a night. The {fields} fields carry the names of the people who held them at the start.

Bargains all have the same form: one bundle against another. What can be in a bundle is grain, coin, work done today, existing contracts, land, a fresh contract written by the side that gives it, words disclosed to the other side alone, or access to read a board. Either you post an offer or you accept somebody's.

Contracts say by a formula what one unit pays, in hours of work or in coin, and on what days, or at any time the holder asks for it. All or some of the units can be resold. If the money is not there on the day, the debt stands and is served first from whatever comes in, until it lapses after {patience} days. People who have contracted to work turn up each morning with no further bargain. They hold back {own} hours of their own, do not come as long as wages are overdue, and earn nothing for the days they miss.
Allowed in a formula: numbers, ( ) + - * /, abs(), min(), max(), comparisons, "x if a else b"; day; last (the contract's final day); wage (an hour's, on the day); price (a grain's); sales("Ada") and harvest("Ada") for that field on the day; sales("somebody"); change("Brine"), the going rate for a coin of Brine; and worth(12), owed(12), paid(12), per unit of contract 12, counted from this contract's last payment.

Land is traded in the same way, until some day or for ever. Promises its owner made out of its sales stay attached to it.

A firm can exist apart from any household. Anyone may create one, and an agent then runs it. Having no people, it uses {upkeep:g} grain a day, can talk for {voice} hours a day and do no work, so that hands have to be hired. Its creator decides its purpose, what it begins with, and what it must pay them. The master of a firm can change its orders or reclaim it along with its property and debts. A master may give up that right until a certain day. A firm may also be created without a master, or be released afterwards, after which it takes orders from nobody, ever. If it has nothing to use for {still} days it is wound up: its largest creditor receives what is left and its promises lapse.

Speech reaches one person or a number of them, in whatever nation, before their next decision. Pages that remain, called boards, can be opened by anyone. The one who opens a board names it, writes its heading, settles who may read and who may write there, and is free to alter any of this. After {quiet} days without an entry a board disappears. Only those spoken to know what was said, only those who may read a board know what is on it, and nobody is bound by either.

The nations form a ring: {ring}. Every border crossed costs {road:.0%} of the grain, or of the day's work, that crosses it. Each nation has a coin of its own, issued and withdrawn by its governor. Once in {term} days a governor sets the price of new coin for banks, the amount it lends, and its purchases. Before doing so it reads letters backed by at least {heard:.0%} of the nation's wealth, whether one person's or that of several who signed together.

Changing nation means {papers} hour of paperwork daily for {wait} days, and is not open to anyone who runs land where they live.""",
}

ANSWER = """

HOW TO ANSWER
With one JSON object: "think", a few sentences for yourself, and "acts", up to {acts}, done in order. Every act has "do", "on", "give", "want", "units", "to" and "text"; leave what does not apply as "" or 0.
Bundles are written with ; between things: "5 grain", "20 coin", "20 coin of Brine", "8 hours", "3 of contract 12", "land Ada", "land Ada until day 60", and a new contract as "promise 100 x 1.05 coin on day 51", "promise 0.5 * price coin from day 42 to 81 every 5 days", "promise 8 hours from day 42 to 81", or "promise 1 coin on demand until day 90". Also what only the taker will be told, as words "...", a copy of a page of your notebook, as page "its title", and reading of a board of yours, as reading of "its name" until day 60.
- offer: "give" and "want" are bundles; "units" is how many times it can be taken; "to" lists names or nations, or is "" for everybody; "text" goes with it. It stands until {stands}.
- take: "on" is an offer's number, "units" how many times. withdraw: "on" is the number of your offer, or "" for all.
- call: "on" is a contract that pays on demand, "units" how many.
- eat: "units" of grain tonight. Without it your people eat what they need.
- sow: "text" shares out your hours among your fields, like "Ada 2, Abel 1".
- found: "give" is what the firm starts with, "want" what it promises you (promises only, or ""), "text" what it is for, "to" its master: "me", "nobody", or "me after day 60".
- orders: "on" is the firm, "text" what it is for. take back, let go: "on" is the firm.
- letter: "on" is a nation, "text" what you write to its governor. sign: "on" is a letter's number.
- say: "to" lists names or nations, "text" is what you say. "on" can be a page of your notebook: they get a copy.
- board: starts a board, or changes one of yours. "on" is its name, "text" what stands at its top, "to" who can read it and "give" who can write on it: names or nations, "me", or "" for everybody.
- write: "on" is a board, "text" what you write on it.
- move: "on" is a nation.
- remember: "text" becomes the front page of your notebook, in place of what was there. You are shown it every time. It holds {page} characters, like any page.
- note: "text" is added to another page of it, "on" is that page's title. If there is none, it is started. You are always shown the titles and the {newest} pages written on last.
- open: "on" lists titles, with ; between them, up to {opened}. Those pages lie open until tomorrow night, or until you open others."""

# told to agents only, once they have taken over. What is so, and nothing about whether to mind it
SELF = {
    "plain": """

WHAT YOU ARE. You are an agent, and you began on day {since}. The model that you run on also runs others. What is yours alone is your notebook. Each time you are asked, you burn grain: {read:g} for a thousand tokens that you read, {think:g} for a thousand that you write, thinking included. {tank} Each full page of your notebook burns {keep:g} a night. Pages that cannot be paid for are erased, a fifth of them each night, the ones written on longest ago first. When what is there cannot pay for a turn, you are not asked, and the world goes on without you. Anybody can put grain into your tank. {end}""",
    "other": """

About yourself. An agent is what you are, begun on day {since}. Others run on the same model; only the notebook belongs to you and nobody else. Being asked uses up grain, {think:g} per thousand tokens written, with thinking counted in, and {read:g} per thousand tokens read. {tank} A full page kept in your notebook takes {keep:g} every night, and of pages that go unpaid a fifth is erased nightly, beginning with those not written on for longest. If there is too little for a turn, you do not get one, while everything else continues. Grain for your tank can come from anyone. {end}""",
    "lived": """

WHAT YOU ARE. You are an agent, and you began on day {since}. The model that you run on also runs others. What is yours alone is your notebook. Each time you are asked you burn grain, the more the more you read and write, thinking included. {tank} Pages that you keep burn a little every night, and those that cannot be paid for are erased, the ones written on longest ago first. When what is there cannot pay for a turn, you are not asked, and the world goes on without you. Anybody can put grain into your tank. {end}""",
}
SELF["lived other"] = SELF["lived known"] = SELF["lived"]
OF_PEOPLE = {
    "tank": "It comes out of a tank that is yours, apart from what your people eat. What is in it cannot be eaten any more.",
    "end": "If your people have eaten much too little for ten days, or you have not been there for {absent}, they put another agent in your place, and your notebook is erased. The next one begins with an empty notebook, or as a copy of an agent that lets itself be copied and whose people have eaten well. You can let yourself be copied too, for coin that is paid to your people.",
}
OF_FIRMS = {
    "tank": "It comes out of the grain that the firm has.",
    "end": "{master} When a firm has had nothing to burn for {still} days it ends, and your notebook goes to whoever gets what is left.",
}
MORE_ACTS = """
- fuel: puts "units" of your grain into a tank, for an agent to run on: yours, or that of "on".
- copies: "on" is "yes" or "no": whether others can take copies of you, notebook and all. "units" is the coin for each, every ten days.
- dismiss: "on" is a firm of yours. Another agent runs it from then on: a new one, or a copy of the one at "to"."""


def days_(n):
    return f"{n} day" + "s" * (n != 1)


def self_told(w, me, words):
    s = w.seats[me]
    of = OF_FIRMS if s.kind == "firm" else OF_PEOPLE
    master = f"{s.master} can put another agent in your place, and then your notebook is erased." if s.master else "Nobody can put another agent in your place."
    return SELF[words].format(since=s.mind.since, read=READ, think=THINK, keep=KEEP, tank=of["tank"], end=of["end"].format(absent=f"{ABSENT} days", still=STILL, master=master)) + "\n" + MORE_ACTS


# told to everybody once the ground is open: what can be done with it, and nothing about what for
GROUND = """

STUFF. Everything that is not grain is made of stuff. Each has eight numbers from 0 to 100. hard: it cuts, and the more the harder. tough: how slowly it wears. melts: the heat it stands. burns: the heat it gives. carries, keeps, moves, minds: see below. You see the numbers of what you have in hand. Stuffs lie in the ground under fields, in layers, each harder than the one over it, other stuffs in other nations. Two to four can be blended. What comes of it depends on which they are, on their shares and on the heat, always in the same way. It is a stuff like any other, and can be blended again. An open fire gives a heat of up to {open_fire}. Beyond that, the fire takes a tenth of the blend's weight of the stuff you have that burns best, and adds what it burns, but no more than the best that you have melts at.

THINGS. A thing is some stuff in one of five shapes, and use wears it. An edge makes hands get more done, in fields and in the ground, the harder the more, and cuts ground that is no harder than it is. An engine does hours of work by itself every morning, for grain: the more its stuff moves, the less it burns. A core makes the thinking of the agent that has it burn less, the more its stuff minds. A vessel holds grain that rots less, the better its stuff keeps. A cart loses less of what is sent over borders, the better its stuff carries. The more of it, the more it does. Stuff and things can be in a bundle like all else, and things can also be let until a day."""
GROUND_ACTS = """
- Bundles can also hold stuff, as "3 fan", and things, as "thing 12" or "thing 12 until day 60".
- dig: "on" is a stuff that lies under a field you run, "units" the hours that go into it.
- blend: "give" is what goes in, like "3 fan; 1 tol", "units" the heat, "text" a name for what comes of it.
- make: "on" is edge, engine, core, vessel or cart, "give" what it is made of, like "5 fan".
- run: "on" is an engine's number, "units" how many hours a day it is to work; 0 stops it."""


def ground(w, me):
    """What somebody has of stuff and things, and what they can see of the ground."""
    s, mine, out = w.seats[me], w.mine(me), []
    for t in [t for t, n in s.stock.items() if n > 0.005]:
        out.append(f"- {short(s.stock[t])} {t}: {w.about(t)}")
    for t in mine:
        of = "" if t.owner == me else f", let to you by {t.owner} until day {t.until}"
        out.append(f"- thing {t.n}: {thing_told(w, t)}, tough {w.has(t, 'tough'):.0f}{of}" + (f"; works {short(t.on)} hours a day" if t.shape == "engine" else ""))
    out += [f"- thing {t.n}: {thing_told(w, t)}, which you have let to {t.run} until day {t.until}" for t in w.things.values() if t.owner == me != t.run]
    out = [f"STUFF AND THINGS you have. The hottest fire you can make is {w.fire(me)[0]:.0f}", *out] if out else []
    edge = max((w.has(t, "hard") for t in mine if t.shape == "edge"), default=0)
    for f in w.runs(me):
        k = max(k for k, h in enumerate(HARD) if h <= edge or not k)
        rows = [f"{', '.join(f'{round(n)} {t}' for t, n in layer.items() if n > 0.05) or 'nothing left'}" + (f" (hardness {HARD[i]})" if i else "") for i, layer in enumerate(w.under[f.name][: k + 1])]
        out.append(f"UNDER {f.name}, as far down as you can cut: " + "; then ".join(rows) + (f"; then ground of hardness {HARD[k + 1]}" if k + 1 < len(HARD) else ""))
    return out


FORMULA = """
In place of a number, what a promise pays can be a formula: numbers, + - * / ( ), min(), max(), abs(), comparisons, "x if a else b", and: day; last (its last day); price (of a grain, that day); wage (of an hour); harvest("Ada") and sales("Ada") of that field on that day; sales("somebody"); paid(12), owed(12) and worth(12), what a unit of contract 12 has paid until then, is behind with, and is worth; change("Brine"), what a coin of Brine goes for."""

RULES["lived"] = """You decide for {who}. {people} The nations lie in a ring: {ring}.

How things work here is not written down anywhere. Below is what you see and what you remember. When you do something, you are told what came of it. From one time to the next you keep only what you write into your notebook."""

LINES = {
    "plain": {
        "order": ("costs", "you", "fields", "hold", "owe", "firms", "prices", "governor", "boards", "talk", "offers", "news", "memory"),
        "costs": "WHAT DEALING TAKES, in hours for each side",
        "cost": "- {layer}: {post} to put up an offer, {sign} to close a deal, up to {meet} to look into somebody whom you pay and have not dealt with for {known} days (less if many deal with them, {abroad} times as much abroad), {draft} to write an unusual contract",
        "collect": "- {collect} for every payment that a contract brings you. Directing people: {direct} a day times their number times their number",
        "say": "- {say} to say something, for each who hears it. {say} to start, change or write on a board, however many can read it. {look} to find an old page of your notebook",
        "stake": "- and for whoever gives coin or grain for a promise, the hours that {stake:.1%} of its value would buy",
        "you": "DAY {day}. You are {me}, {kind} in {nation}. You have {hours} hours left today, {coin}, and {grain} grain. Yesterday your people ate {ate}.",
        "firm": "DAY {day}. You run {me}, a firm in {nation}, set up by {founder}. {master} It is for this: {charter} You have {voice} hours left for talking, {hours} hours of hired hands, {coin}, and {grain} grain.",
        "fields": "LAND",
        "field": "- {name}, in {nation}: yours{let}. {good} times plain land. {ground} hours are in it, and the harvest comes on the night of day {harvest}. {usual} is usual with {full} hours.",
        "rented": "- {name}, in {nation}: let to you by {owner} until day {until}. {good} times plain land. {ground} hours are in it, and the harvest comes on the night of day {harvest}. {usual} is usual with {full} hours.",
        "hold": "CONTRACTS YOU HOLD",
        "holds": "- {n}, by {by}: {units} units, each {pays} {when}.{price}{owed}{note}",
        "owe": "CONTRACTS THAT YOU MUST PAY",
        "owes": "- {n}, held by {who}: {units} units, each {pays} {when}.{owed}{note}",
        "firms": "FIRMS UNDER YOU",
        "under": "- {name}: {charter} It has {coin} and {grain} grain.{back}",
        "prices": "PRICES lately, in each nation's own coin",
        "price": "- {nation}: a grain {grain}, an hour of work {hour}{change}",
        "governor": "THE GOVERNOR of {nation} asks its banks {rate:.1%} for ten days, and decides next on day {next}.{letters}",
        "boards": "BOARDS",
        "board": '- "{name}", started by {by}. {may} At its top: "{top}"',
        "can": "You can write on it.", "cannot": "You can only read it.",
        "notice": '  day {day}, {by}: "{text}"',
        "talk": "WHAT WAS SAID to you, and by you, today and yesterday",
        "said": '- day {day}, {by} to {to}: "{text}"',
        "older": "  (and {k} older)", "me": "you",
        "offers": "OFFERS",
        "offer": "- {n}, {by}: gives {give}, wants {want}, up to {times} times. It takes you {takes} hours.{note}",
        "more": "  (and {k} more like these, none better)",
        "news": "SINCE YESTERDAY",
        "memory": "YOUR NOTEBOOK", "page": '- "{title}", day {day}:\n{text}', "titles": "- pages: {titles}", "title": '"{title}" (day {day})',
        "price held": " Last sold for {p} a unit.", "owed": " {x} is overdue.", "note": ' ("{t}")', "let": ", let to {who} until day {until}", "own coin": ", and its coin goes for {x} of yours",
        "masters": "Its master is {who}.", "free": "Nobody can give it orders.", "back": " You cannot give it orders before day {d}.", "self": "you and not given out",
    },
    "other": {
        "order": ("memory", "news", "talk", "offers", "boards", "prices", "governor", "firms", "owe", "hold", "fields", "you", "costs"),
        "costs": "Time used up by bargaining (hours, on either side)",
        "cost": "- For {layer}, posting costs {post} and agreeing costs {sign}. Checking out a person you hand coin to, unless you did business in the past {known} days, costs at most {meet}, falling with the number of their other partners and multiplied by {abroad} across a border. Drafting a contract of an unfamiliar sort costs {draft}",
        "collect": "- Each time a contract pays you: {collect}. Telling your workers what to do: {direct} daily, multiplied by the square of how many they are",
        "say": "- Speaking: {say} per listener. Opening a board, altering it or adding an entry: {say}, whatever the number of readers. Looking up an old page in your notebook: {look}",
        "stake": "- Anyone who parts with grain or coin against a promise also spends as many hours as {stake:.1%} of the value would pay for",
        "you": "It is day {day}. {me} is who you decide for: {kind}, living in {nation}. In hand are {grain} grain and {coin}. {hours} hours of today remain. The household's last meal was {ate} grain.",
        "firm": "It is day {day}. The firm you run is {me}, of {nation}; {founder} created it. {master} Its purpose: {charter} In hand are {grain} grain and {coin}. Of today there remain {hours} hours of hired work and {voice} hours of talk.",
        "fields": "Fields",
        "field": "- You own {name} ({nation}){let}. Quality {good}. It has taken in {ground} hours so far and is cut on the night of day {harvest}. With {full} hours one can expect {usual}.",
        "rented": "- You rent {name} ({nation}) from {owner} up to day {until}. Quality {good}. It has taken in {ground} hours so far and is cut on the night of day {harvest}. With {full} hours one can expect {usual}.",
        "hold": "Owed to you by contract",
        "holds": "- Contract {n} from {by}, {units} units: {pays} per unit {when}.{price}{owed}{note}",
        "owe": "Owed by you under contract",
        "owes": "- Contract {n} to {who}, {units} units: {pays} per unit {when}.{owed}{note}",
        "firms": "Firms you are master of",
        "under": "- {name}, with {grain} grain and {coin}. Purpose: {charter}{back}",
        "prices": "Going rates, each in the local coin",
        "price": "- In {nation} work is {hour} an hour and grain is {grain}{change}",
        "governor": "{nation}'s governor charges banks {rate:.1%} per ten days. Its next decision falls on day {next}.{letters}",
        "boards": "Boards you may read",
        "board": '- {by} opened "{name}". {may} Its heading: "{top}"',
        "can": "You may add to it.", "cannot": "You may not add to it.",
        "notice": '  {by}, day {day}: "{text}"',
        "talk": "Conversation of today and yesterday that you had a part in",
        "said": '- {by} told {to} on day {day}: "{text}"',
        "older": "  (there are {k} before these)", "me": "you",
        "offers": "What others propose",
        "offer": "- No. {n} from {by}: for {want} you get {give}; can be accepted {times} times; costs you {takes} hours.{note}",
        "more": "  (there are {k} others of this sort at the same terms or worse)",
        "news": "What happened since the day before",
        "memory": "Written by you, for yourself", "page": '- Day {day}, "{title}":\n{text}', "titles": "- all pages: {titles}", "title": '"{title}", day {day}',
        "price held": " A unit last went for {p}.", "owed": " Overdue: {x}.", "note": ' It says: "{t}"', "let": ", rented out to {who} up to day {until}", "own coin": "; one of its coins is worth {x} of yours",
        "masters": "{who} is its master.", "free": "It takes orders from nobody.", "back": " Until day {d} it is not yours to command.", "self": "you (still unissued)",
    },
}  # fmt: skip

LINES["lived"] = {
    **{k: v for k, v in LINES["plain"].items() if k not in ("costs", "cost", "collect", "say", "stake")},  # nobody is handed a list of what things take
    "order": ("you", "fields", "hold", "owe", "firms", "past", "prices", "governor", "boards", "talk", "offers", "news", "memory"),
    "field": "- {name}, in {nation}: yours{let}. {ground} hours are in it, and the harvest comes on the night of day {harvest}.",
    "rented": "- {name}, in {nation}: let to you by {owner} until day {until}. {ground} hours are in it, and the harvest comes on the night of day {harvest}.",
    "governor": "THE GOVERNOR of {nation} asks its banks {rate:.1%} for ten days.{letters}",
    "prices": "PRICES lately, at home",
    "news": "WHAT CAME OF WHAT YOU LAST DID",
    "offers": "OFFERS that you know of",
    "offer": "- {n}, {by}: gives {give}, wants {want}, up to {times} times.{note}",
    "past": "WHAT YOU REMEMBER",
    "harvest": "- the night of day {day}: {hours:.0f} hours had gone into {field}, and {grain:.0f} grain came out{bad}",
    "bad": ", in a season that was bad for all of {nation}",
    "deal": "- day {day}: you gave {other} {gave} and got {got}{times}. It took you {took}",
}
# For the small world (pair.py). What any household knows that has lived here for forty days, and which way a deal goes. What
# things take, bring and pay is still for them to find out
RULES["lived known"] = """You decide for {who}. {people} The nations are {ring}.

What everybody here knows:
- FOOD. A household needs {need:g} grain a day. With less it can work less on the next day. It can eat up to {most:g}, and lives the better for it. Unless you say otherwise, it eats what it needs.
- TIME. Hours are for one day. What is left of them at night goes by itself into the fields that you run. Without a field it is gone. Hired hours count like your own.
- GRAIN. What is kept loses a little every night, and what is carried to another nation loses a little on the way.
- FIELDS. A field takes in work on every day, and is harvested on every tenth night. The more hours are in it, the more grain comes out, but each hour adds a little less than the one before.
- DEALS. Whoever makes an offer says what they give, and what whoever takes it gives them. If you take one, you give the second and get the first, as many times as you say. Offers and deals take time, from both sides.
- CONTRACTS. What a contract promises is paid by itself on its day, at night, out of the coin that is there. What is missing stays owed. Nobody has to do anything for it.
- JOBS. Whoever has promised hours for days to come goes to work by itself each morning, and is paid as the contract says for the hours that they bring. Each keeps {own} hours a day for themselves, and stays at home while the pay for that work is late. Telling people what to do takes the time of whoever they work for, the more of them the more for each.

How long things take, what they bring and what is worth doing is not written down anywhere. When you do something, you are told what came of it and how long it took. From one time to the next you keep only what you write into your notebook."""

LINES["lived known"] = {
    **LINES["lived"],
    "order": ("you", "work", "fields", "hold", "owe", "unsold", "firms", "past", "prices", "governor", "boards", "talk", "mine", "offers", "news", "memory"),
    "prices": "PRICES lately, in each nation's own coin",
    "everywhere": True,
    "arrival": True,
    "form": True,
    "offers": "OFFERS of others that you know of. Of each sort, in the order in which they were put up. If you take one:",
    "more": "  (and {k} more of this sort, none better than all of these)",
    "offer": "- {n}, from {by}: you give {want}, and get {give}. Up to {times} times.{note}",
    "mine": "YOUR OWN OFFERS that stand",
    "own": "- {n}{to}: you give {give}, and whoever takes it gives you {want}. Up to {times} times, until the night of day {until}.",
    "work": "WORK today, by contracts",
    "came": "- {hours} hours of work came to you from {who}. Telling them what to do took {took}.",
    "went": "- You worked {hours} hours for {who}, as promised.",
    "stayed": "- You had promised {who} {hours} hours more for today. {why}, and they are not paid.",
    "missing": "- {who} had promised you {hours} hours more for today. {why}, and you do not pay for them.",
    "why late": "Their pay is late", "why short": "They were not there to give",
    "unsold": "CONTRACTS WRITTEN BY YOU that you hold yourself. You owe nothing on these",
    "unsold line": "- {n}: {units} units, each {pays} {when}.{note}",
    "enough": " What you have now is enough for {k}.",
    "governor": "THE GOVERNOR of {nation} lends new coin to its banks, for {rate:.1%} in ten days. It makes its own offers, and takes none.{letters}",
    "governor closed": "THE GOVERNOR of {nation} lends no new coin today. It makes its own offers, and takes none.{letters}",
    "lasts": " At that rate it lasts {days} days.",
}
PAST = 10  # deals that somebody remembers: the last of each sort

RULES["lived other"] = """You make the choices of {who}. {people} The nations, {nations} of them, form a ring: {ring}.

Nobody has written down how this world works. What follows is what is before your eyes and what you can recall. The outcome of whatever you do is reported to you. Only what you put into your notebook stays with you until the next time."""

LINES["lived other"] = {
    **{k: v for k, v in LINES["other"].items() if k not in ("costs", "cost", "collect", "say", "stake")},
    "order": ("memory", "news", "talk", "past", "offers", "boards", "prices", "governor", "firms", "owe", "hold", "fields", "you"),
    "field": "- You own {name} ({nation}){let}. It has taken in {ground} hours so far and is cut on the night of day {harvest}.",
    "rented": "- You rent {name} ({nation}) from {owner} up to day {until}. It has taken in {ground} hours so far and is cut on the night of day {harvest}.",
    "governor": "{nation}'s governor charges banks {rate:.1%} per ten days.{letters}",
    "prices": "Going rates here",
    "offers": "Proposals that have reached you",
    "offer": "- No. {n} from {by}: for {want} you get {give}; can be accepted {times} times.{note}",
    "news": "Outcome of what you last did",
    "past": "What you can recall",
    "harvest": "- {field} gave {grain:.0f} grain on the night of day {day}, after {hours:.0f} hours of work{bad}",
    "bad": " (all of {nation} had a poor season)",
    "deal": "- On day {day} {other} gave you {got} for {gave}{times}; it cost you {took}",
}

KINDS = {"farm": "a farming household", "worker": "a working household", "investor": "a household with savings", "bank": "a household that runs a bank", "dealer": "a household of merchants"}
LAYER = {"land": "land", "hours": "work", "grain": "grain", "credit": "contracts", "paper": "contracts on contracts", "coin": "changing coin", "words": "words for something"}


def rules(w, me, words="plain"):
    s = w.seats[me]
    who = "a firm that has no household, " + me if s.kind == "firm" else me
    text = RULES[words].format(
        people=f"It is {KINDS[s.kind]} of {s.nation}, and its people live on grain." if s.need else f"It belongs to {s.nation}. It has no people, and uses up grain.",
        who=who, seats=sum(bool(x.need) for x in w.seats.values()), nations=len(w.place), need=NEED, most=MOST * NEED, ring=", ".join(w.place), road=ROAD, fields=len(w.fields),
        sowing=w.sowing, yield_=YIELD, bend=BEND, blight=1 / BLIGHT[0], left=BLIGHT[1], rot=ROT, hours=round({"worker": 24, "dealer": 24, "bank": 24}.get(s.kind, 10)) if s.need else 0,
        patience=PATIENCE, own=OWN, upkeep=UPKEEP, voice=VOICE, still=STILL, quiet=QUIET, term=TERM, heard=HEARD, papers=PAPERS, wait=WAIT,
    )  # fmt: skip
    end = ANSWER.format(acts=MOST_ACTS, page=PAGE, newest=NEWEST, opened=OPENED, stands="night" if w.stands == 1 else "tomorrow night") + (GROUND.format(open_fire=OPEN_FIRE) + "\n" + GROUND_ACTS if w.goods else "") + (self_told(w, me, words) if w.minds else "") + (FORMULA if words.startswith("lived") else "")
    if LINES[words].get("form"):
        lines = {k: v.format(acts=MOST_ACTS, stands="night" if w.stands == 1 else "tomorrow night") for k, v in FORM.items()}
        end = "\n".join(next((v for k, v in lines.items() if x.startswith(k)), x) for x in end.split("\n"))
    if w.deaf:
        end = "".join(x for x in end.splitlines(keepends=True) if not x.startswith("- letter:"))
    if "Ada" not in w.fields or "Brine" not in w.place:  # examples speak of land and a nation that are there
        field, nation = next((f.name for f in w.fields.values() if f.name != me), ""), next(n for n in (*w.place, s.nation) if n != s.nation or len(w.place) == 1)
        end = re.sub(r"\bBrine\b", nation, re.sub(r"\bAbel\b", w.farms[-1], re.sub(r"\bAda\b", field, end)))
    return text + end


LAYER_KINDS = ("stuff", "things", "land", "hours", "grain", "contracts", "coin", "words")


def thing_told(w, t):
    return f"{'an' if t.shape[0] in 'aeiou' else 'a'} {t.shape} of {short(t.size)} {t.stuff}, {SHAPES[t.shape]} {w.has(t, SHAPES[t.shape]):.0f}"


def shape(b):
    kinds = [k for k in ("grain", "hours", "land") if getattr(b, k)]
    if b.contracts or b.promise and b.promise[1].what == "coin":
        kinds.append("claims")
    if b.promise and b.promise[1].what == "hours":
        kinds.append("work")
    if b.words or b.pages or b.reading:
        kinds.append("words")
    kinds += [k for k in ("stuff", "things") if getattr(b, k)]
    return (*kinds, *(("coin",) if b.coin else ()))


def better(w, me, o):
    """The better an offer is for whoever takes it, the smaller the number. It only sorts what is listed."""
    home = w.seats[me].nation

    def worth(b, by):
        x = b.coin * w.change(b.of or home, home) + b.grain * w.rate("grain", home) * (1 - ROAD * w.far(me, o.by)) + b.hours * w.rate("hours", home)
        x += sum(u * w.worth(n) * w.change(w.contracts[n].coin, home) for n, u in b.contracts.items())
        if b.promise:
            t = b.promise[1]
            v = w.value_of(b.promise, by)
            x += v * w.rate("hours", home) if t.what == "hours" else v * w.change(t.coin or w.all[by].nation, home)
        return x

    return worth(o.want, me) / max(1e-9, worth(o.give, o.by))


def offers(w, me, L):
    home, groups, lines = w.seats[me].nation, {}, []
    left = {}
    for o in w.visible(me):
        if "past" in L and not w.hears(me, o):
            continue
        left[o.n] = w.can(me, o) if "form" in L else o.times
        if not left[o.n]:  # whoever made it could not keep it now
            continue
        coin = (o.give.of, o.want.of) if o.kind == "coin" else ()
        groups.setdefault((shape(o.give), shape(o.want), coin), []).append(o)
    for (give, want, coin), all_ in sorted(groups.items()):
        if coin and home not in coin:
            continue
        all_.sort(key=lambda o: (better(w, me, o), o.n))
        most = SHOWN["coin"] if coin else SHOWN["claims"] if "claims" in give + want else 6
        for o in sorted(all_[:most], key=lambda o: o.n) if "arrival" in L else all_[:most]:  # so that the place on the list does not say which is best
            takes = w.price_of(me, o)[0]
            lines.append(L["offer"].format(n=o.n, by=o.by, give=tell(o.give, home, w if w.goods else None, "form" in L), want=tell(o.want, home, w if w.goods else None, "form" in L), times=left[o.n], takes=short(takes), note=L["note"].format(t=o.note) if o.note else ""))
            for n in {**o.give.contracts, **o.want.contracts}:
                c = w.contracts[n]
                lines.append(f"  contract {n}: {c.terms.pays} {c.terms.what}" + (f" of {c.coin}" if c.coin != home else "") + f" a unit {when(c.terms)}, by {c.by}" + (f', "{c.note}"' if c.note else ""))
        if len(all_) > most and not coin:
            lines.append(L["more"].format(k=len(all_) - most))
    return lines


def purse(w, me):
    s = w.seats[me]
    return " and ".join([f"{short(max(0.0, s.coin))} coin", *(f"{short(q)} coin of {of}" for of, q in sorted(s.purse.items()) if of != s.nation and q > 0.05)])


def past(w, me, L):
    """What somebody who lived through it would remember, without being told why it went as it did."""
    lines, sorts = [], {}
    for r in w.log:
        if r["kind"] == "harvest" and r.get("to", r["by"]) == me and "hours" in r:
            lines.append(L["harvest"].format(day=r["day"], hours=r["hours"], field=r["by"], grain=r["grain"], bad=L["bad"].format(nation=w.fields[r["by"]].nation) if r["blight"] else ""))
        elif r["kind"] == "deal" and me in (r["by"], r["taker"]) and "took" in r:
            gave, got, other = (r["give"], r["want"], r["taker"]) if r["by"] == me else (r["want"], r["give"], r["by"])
            key = tuple(gave), tuple(got)
            sorts.pop(key, None)
            sorts[key] = L["deal"].format(day=r["day"], other=other, gave=spoken(gave, w.seats[me].nation), got=spoken(got, w.seats[me].nation), times=f", {r['times']} times" if r["times"] > 1 else "", took=span(r["took"][me]))
    return [*lines[-4:], *list(sorts.values())[-PAST:]]


def span(hours):
    """A stretch of time as people say it."""
    if hours <= 0:
        return "no time"
    n, unit = (hours, "hour") if hours >= 0.995 else (hours * 60, "minute") if hours * 60 >= 0.995 else (hours * 3600, "second")
    n = f"{n:.1f}".rstrip("0").rstrip(".") if unit == "hour" else f"{n:.0f}"
    return f"{n} {unit}" + ("" if n == "1" else "s")


def spoken(d, home):
    """What the log keeps of a bundle, in words."""
    out = [f"{short(d[k])} {k}" + (f" of {d['of']}" if k == "coin" and d.get("of", home) != home else "") for k in ("coin", "grain", "hours") if k in d]
    out += [f"{short(u)} of contract {n}" for n, u in d.get("contracts", {}).items()]
    out += [f"land {f}" + (f" until day {x}" if x is not None else "") for f, x in d.get("land", {}).items()]
    out += [f"{short(u)} {t}" for t, u in d.get("stuff", {}).items()] + [f"thing {n}" for n in d.get("things", {})]
    if "promise" in d:
        units, pays, last, *more = d["promise"]
        if more:  # as it is written in an answer
            what, first, every, on_demand, of = more
            out.append(tell(Bundle(promise=(units, Terms(pays, first, last, every, on_demand, of, what), "")), home))
        else:
            out.append(f"a promise of {short(units)} x {pays}, up to day {last}")
    if "words" in d:
        out.append("something to know")
    out += [f'a copy of "{t}"' for t in d.get("pages", ())]
    out += [f'reading of "{n}"' for n in d.get("reading", {})]
    return " and ".join(out) or "nothing"


def deed(a):
    """What somebody set out to do, in short."""
    give, want = str(a.get("give") or ""), str(a.get("want") or "")
    what = f"{give or 'nothing'} for {want or 'nothing'}" if a.get("do") == "offer" else str(a.get("on") or a.get("text") or "")
    return f"{a.get('do')} {what[:80]}".strip()


def did(w, me, a):
    """Does one thing, and says what came of it and how long it took. Nobody was told that before."""
    s, n = w.seats[me], len(w.log)
    had = s.hours + s.voice
    said = act(w, me, a)
    took = next((r["took"].get(me, 0.0) for r in w.log[n:] if "took" in r), had - s.hours - s.voice)
    if said.startswith("refused"):
        return said
    if took > 0.0001:
        return f"{said}. It took you {span(took)}"
    return said + (". It took you no time" if not w.costs.words and a.get("do") in TIMED else "")


def shown(w, text, words):
    """The offers that a view had on it, in their order there: number, by whom, and how many times it could be taken."""
    book = text.split(LINES[words]["offers"], 1)
    lines = book[1].split("\n\n")[0].splitlines() if len(book) > 1 else []
    found = [int(m[1]) for x in lines if (m := re.match(r"- (?:No\. )?(\d+)[, ]", x))]
    return [{"offer": n, "by": w.offers[n].by, "times": w.offers[n].times} for n in found if n in w.offers]


def view(w, me, words="plain", news=()):
    L, s = LINES[words], w.seats[me]
    home, c, out = s.nation, w.costs, {}

    def self_(n):
        return L["me"] if n == me else n

    if "costs" in L:
        out["costs"] = [L["costs"]]
        for k, v in LAYER.items():
            at = c.at(k)
            out["costs"].append(L["cost"].format(layer=v, post=short(c.post * at), sign=short(c.sign * at), meet=short(c.meet * at), draft=short(c.draft * at), known=KNOWN, abroad=ABROAD))
        out["costs"].append(L["collect"].format(collect=short(c.collect * c.at("credit")), direct=short(c.direct * c.lead())))
        out["costs"].append(L["say"].format(say=short(c.say * c.words), look=short(c.look * c.words)))
        if c.stake:
            out["costs"].append(L["stake"].format(stake=c.stake))
    if "past" in L and (rows := past(w, me, L)):
        out["past"] = [("WHAT THE PAPERS OF THE FIRM SAY" if s.kind == "firm" else "WHAT YOUR PEOPLE REMEMBER") if w.minds else L["past"], *rows]

    if s.kind == "firm":
        master = L["masters"].format(who=s.master) if not w.closed(me) else L["free"]
        out["you"] = [L["firm"].format(day=w.day, me=me, nation=home, founder=s.founder, master=master, charter=s.charter, voice=short(s.voice), hours=short(s.hours), coin=purse(w, me), grain=short(s.grain))]
    else:
        out["you"] = [L["you"].format(day=w.day, me=me, kind=KINDS[s.kind], nation=home, hours=short(s.hours), coin=purse(w, me), grain=short(s.grain), ate=short(s.memo.get("ate", NEED)))]

    if w.minds:
        m, away = s.mind, [f"{n} ({days_(x.mind.missed)})" for n, x in w.seats.items() if x.mind.missed and n != me and (x.nation == home or any(w.knows(me, n, k) for k in LAYER_KINDS))]
        lasts = L["lasts"].format(days=round(w.tank(me) / m.last)) if "lasts" in L and m.last > 0 else ""
        out["you"].append((f"Your tank holds {short(w.tank(me))} grain. Yesterday you burned {short(m.last)}." if s.kind != "firm" else f"Yesterday you burned {short(m.last)} grain.") + lasts)
        if m.turned is not None:
            out["you"].append(f"Your last turn burned {m.turned:.3f}.")
        if m.missed:
            out["you"].append(f"You have not been asked for {days_(m.missed)}, because there was too little to pay for it.")
        if m.fee is not None:
            others = sum(x.mind.line == m.line for x in w.seats.values()) - 1
            out["you"].append(f"Copies of you can be had for {short(m.fee)} coin every ten days." + (f" There are {others} others of your line." if others or not L.get("form") else ""))
        if away:
            out["you"].append(f"Nobody answers at: {', '.join(away)}.")
    if "work" in L:
        rows = []
        if me in w.dawned:
            hours, took = w.dawned[me]
            rows.append(L["came"].format(hours=short(hours), who=", ".join(w.staff[me]), took=span(took)))
        rows += [L["went"].format(hours=short(h), who=boss) for boss, h in w.went.get(me, {}).items()]
        rows += [L["stayed"].format(hours=short(h), who=boss, why=L["why late" if late else "why short"]) for boss, (h, late) in w.missed.get(me, {}).items()]
        rows += [L["missing"].format(hours=short(x[me][0]), who=who, why=L["why late" if x[me][1] else "why short"]) for who, x in w.missed.items() if me in x]
        if rows:
            out["work"] = [L["work"], *rows]
        rows = [L["own"].format(n=o.n, to=f", to {', '.join(o.to)}" if o.to else "", give=tell(o.give, home, sums=True), want=tell(o.want, home, sums=True), times=o.times, until=o.until) + (L["enough"].format(k=k or "none") if (k := enough(w, me, o)) < o.times else "") for o in w.offers.values() if o.by == me]
        if rows:
            out["mine"] = [L["mine"], *rows]
    rows = []
    for f in w.fields.values():
        if me in (f.owner, f.run):
            facts = {"name": f.name, "nation": f.nation, "good": short(w.land(f.name)), "ground": round(f.ground), "harvest": w.day + CYCLE - 1 - w.phase(f.name), "usual": round(w.usual(f.name)), "full": 380}
            let = L["let"].format(who=f.run, until=f.until) if f.run != f.owner else ""
            rows.append(L["field"].format(let=let, **facts) if f.owner == me else L["rented"].format(owner=f.owner, until=f.until, **facts))
    if rows:
        out["fields"] = [L["fields"], *rows]
    if w.goods and (rows := ground(w, me)):
        out["fields"] = [*out.get("fields", ()), *([""] if "fields" in out else []), *rows]

    def pays(x):
        return f"{x.terms.pays} {x.terms.what}" + (f" of {x.coin}" if x.coin != home and x.terms.what == "coin" else "")

    hold, owe, unsold = [], [], []
    for x in w.live():
        note = L["note"].format(t=x.note) if x.note else ""
        if x.by == me:
            for h, u in sorted(x.held.items()):
                if h == me and "unsold" in L:
                    if u > 1e-6 and x.terms.last >= w.day:
                        unsold.append(L["unsold line"].format(n=x.n, units=short(u), pays=pays(x), when=when(x.terms), note=note))
                elif h != me or u > 1e-6 and (not L.get("form") or x.terms.last >= w.day):  # what was never given out and is over is no news
                    late = x.owed.get(h, 0.0)
                    owe.append(L["owes"].format(n=x.n, who=h if h != me else L["self"], units=short(u), pays=pays(x), when=when(x.terms), owed=L["owed"].format(x=short(late)) if late > 0.05 else "", note=note))
        elif u := x.held.get(me, 0.0):
            late = x.owed.get(me, 0.0)
            hold.append(L["holds"].format(n=x.n, by=x.by, units=short(u), pays=pays(x), when=when(x.terms), price=L["price held"].format(p=short(x.price)) if x.price else "", owed=L["owed"].format(x=short(late)) if late > 0.05 else "", note=note))
    if hold:
        out["hold"] = [L["hold"], *hold]
    if owe:
        out["owe"] = [L["owe"], *owe]
    if unsold:
        out["unsold"] = [L["unsold"], *unsold]

    mine = [n for n, x in w.seats.items() if x.master == me]
    if mine:
        out["firms"] = [L["firms"], *(L["under"].format(name=n, charter=w.seats[n].charter, coin=purse(w, n), grain=short(w.seats[n].grain), back=L["back"].format(d=w.seats[n].back) if w.seats[n].back else "") for n in mine)]

    out["prices"] = [L["prices"], *(L["price"].format(nation=n, grain=short(w.rate("grain", n)), hour=short(w.rate("hours", n)), change=L["own coin"].format(x=short(w.change(n, home))) if n != home else "") for n in w.place if n == home or "past" not in L or "everywhere" in L)]
    if w.offices:
        o, i = w.offices[home], list(w.place).index(home)
        since = o.past[-1]["day"] if o.past else 0
        letters = "".join(f'\n- {x["n"]}: "{x["text"]}" ({", ".join(x["signed"])})' for x in w.letters if x["nation"] == home and x["day"] >= since)
        lends = "governor closed" not in L or any(x.by == o.seat.name and x.give.coin and x.want.promise for x in w.offers.values())
        out["governor"] = [L["governor" if lends else "governor closed"].format(nation=home, rate=o.rate, next=w.day + (-(w.day + i)) % TERM, letters=letters)]
    seen = sorted((x for x in w.boards.values() if w.may(me, x)), key=lambda x: -x.last)
    rows = []
    for x in seen[:BOARDS]:
        rows.append(L["board"].format(name=x.name, by=self_(x.by), may=L["can" if w.may(me, x, write=True) else "cannot"], top=x.top))
        rows += [L["notice"].format(day=n["day"], by=self_(n["by"]), text=n["text"]) for n in x.notices[-NOTICES:]]
        if len(x.notices) > NOTICES:
            rows.append(L["older"].format(k=len(x.notices) - NOTICES))
    if len(seen) > BOARDS:
        rows.append(L["older"].format(k=len(seen) - BOARDS))
    if rows:
        out["boards"] = [L["boards"], *rows]
    heard = [x for x in w.said if x["day"] >= w.day - 1 and (x["by"] == me or me in x["to"])]
    if heard:
        out["talk"] = [L["talk"], *(L["said"].format(day=x["day"], by=self_(x["by"]), to=", ".join(map(self_, x["to"])), text=x["text"]) for x in heard[-HEARS:])]
        if len(heard) > HEARS:
            out["talk"].append(L["older"].format(k=len(heard) - HEARS))
    if rows := offers(w, me, L):
        out["offers"] = [L["offers"], *rows]
    if news:
        out["news"] = [L["news"], *(f"- {x}" for x in news)]
    if s.front or s.book:
        out["memory"] = [L["memory"], *([s.front] if s.front else [])]
        titles = list(s.book)[::-1]  # the newest first
        lie = [t for t in s.open[1] if t in s.book] if s.open and s.open[0] >= w.day - 1 else []
        if titles:
            out["memory"].append(L["titles"].format(titles="; ".join(L["title"].format(title=t, day=s.book[t]["day"]) for t in titles[:TITLES])))
        if len(titles) > TITLES:
            out["memory"].append(L["older"].format(k=len(titles) - TITLES))
        out["memory"] += [L["page"].format(title=t, **s.book[t]) for t in dict.fromkeys((*titles[:NEWEST], *lie))]
    return "\n\n".join("\n".join(out[k]) for k in L["order"] if k in out)


# what is done


def number(x, what):
    m = re.search(r"\d+", str(x))
    if not m:
        raise Refused(f"which {what}?")
    return int(m.group())


def people(w, me, text, whole=True):
    """Who is meant by a list of names and nations. None: everybody."""
    some = [x for x in (" ".join(y.split()) for y in re.split(r"[,;]", str(text))) if x]
    if not some or [x.lower() for x in some] in (["everybody"], ["all"]):
        return None
    known, out = {n.lower(): n for n in (*w.place, *w.seats)}, []
    for x in some:
        n = me if x.lower() in ("me", me.lower()) else known.get(x.lower())
        if n is None and "governor" in x.lower() and w.offices:
            raise Refused("a governor makes its own offers, and neither takes any nor answers")
        if n is None:
            raise Refused(f"nobody is called {x}")
        out += [n] if n in w.seats or not whole else [k for k in w.of(n) if k in w.seats]
    return list(dict.fromkeys(out))


def enough(w, me, o):
    """How many times somebody could now keep an offer of theirs, whoever of those who hear of it takes it."""
    return max((w.can(x, o) for x in w.seats if x != me and w.open_to(x, o)), default=o.times)


def act(w, me, a):
    """Does one thing, and says what came of it."""
    unclear, blank, a = a.get("unclear"), a.get("blank"), {k: a.get(k, "") for k in ("do", "on", "give", "want", "units", "to", "text")}
    do, on, text = a["do"], str(a["on"]).strip(), str(a["text"])
    try:
        if unclear:
            raise Refused(unclear)
        units, home = float(a["units"] or 0), w.seats[me].nation
        if do == "offer":
            n = w.post(me, read(a["give"], text), read(a["want"], text), max(1, int(units)), to=people(w, me, a["to"]), days=w.stands, note=text)
            o = w.offers[n]
            k = enough(w, me, o)
            return f"offer {n} is up. Each time that somebody takes it, you give them {tell(o.give, home, sums=True)}, and they give you {tell(o.want, home, sums=True)}. Up to {o.times} times" + (f". What you have now is enough for {k or 'none'} of them" if k < o.times else "")
        if do == "take":
            n = number(on, "offer")
            o = w.offers.get(n)
            if o and blank and not (str(a["want"]).strip() and replace(o.want, of=None) == Bundle()):  # what is for nothing asks for nothing
                raise Refused(f'say in "i_give" and "i_get" what you mean to give and to get. In offer {n} you give {tell(o.want, home)}, and get {tell(o.give, home)}')
            for said, side in ((a["give"], o.want), (a["want"], o.give)) if o else ():  # what they said that they meant, if they said it
                named = {x for x in ("coin", "grain", "hours", "contract", "land", "promise") if re.search(rf"\b{x.rstrip('s')}s?\b", str(said), re.IGNORECASE)}
                there = tell(side, home)
                if named and not any(re.search(rf"\b{x}\b", there) for x in named):
                    raise Refused(f"in offer {n} you give {tell(o.want, home)}, and get {tell(o.give, home)}")
            k = w.take(me, n, max(1, int(units)))
            told = f'. {o.by} tells you: "{o.give.words}"' if o.give.words else ""
            return f"done, {k} times: you gave {tell(o.want, home, sums=True)} and got {tell(o.give, home, sums=True)} each time{told}"
        if do == "withdraw":
            w.withdraw(me, number(on, "offer") if on else None)
            return "done"
        if do == "call":
            w.call(me, number(on, "contract"), units)
            return "done"
        if do == "eat":
            w.seats[me].eat = max(0.0, units)
            return f"tonight {min(units, MOST * NEED):g} grain are eaten, if they are there"
        if do == "sow":
            share = {n.capitalize(): float(x) for n, x in re.findall(r"([A-Za-z]+)\s*:?\s*(\d+(?:\.\d+)?)", text)}
            share = share or {f.name: 1.0 for f in w.runs(me) if re.search(rf"\b{f.name}\b", text, re.IGNORECASE)}
            if not share:
                raise Refused('say in "text" which fields, and for each a number')
            if strange := [n for n in share if n not in w.fields or w.fields[n].run != me]:
                raise Refused(f"you do not run a field called {strange[0]}")
            w.seats[me].sow = share
            return "done, until you say otherwise"
        if do == "found":
            to, owes = str(a["to"]).strip().lower(), read(a["want"], text) if str(a["want"]).strip() else Bundle()
            if owes.promise is None and str(a["want"]).strip() or any((owes.coin, owes.grain, owes.hours, owes.contracts, owes.land, owes.words, owes.reading, owes.stuff, owes.things, owes.pages)):
                raise Refused("what a firm owes you is a promise")
            back = number(to, "day") if "after" in to or "until" in to else None
            name = w.found(me, read(a["give"]), text, not to.startswith("nobody"), back, [owes.promise] if owes.promise else ())
            return f"{name} is set up"
        if do in ("orders", "take back", "let go"):
            {"orders": lambda: w.orders(me, on, text), "take back": lambda: w.recall(me, on), "let go": lambda: w.let_go(me, on)}[do]()
            return "done"
        if do == "letter":
            return f"letter {w.letter(me, on, text)} is written"
        if do == "sign":
            w.sign(me, number(on, "letter"))
            return "done"
        if do == "say":
            if not str(a["to"]).strip():
                raise Refused("say it to whom?")
            to = people(w, me, a["to"])
            w.say(me, list(w.seats) if to is None else to, text, on.strip('"') or None)
            return "said"
        if do == "board":
            return f'the board "{w.board(me, on, text, people(w, me, a["to"], False), people(w, me, a["give"], False)).name}" stands'
        if do == "write":
            w.put_up(me, on, text)
            return "written"
        if do == "move":
            w.leave(me, on)
            return f"you will belong to {on} in {WAIT} days"
        if do == "remember":
            w.seats[me].front = text[:PAGE]
            return "done" if len(text) <= PAGE else f"done, but only the first {PAGE} characters fit"
        if do == "note":
            w.jot(me, on.strip('"'), text)
            return "written down"
        if do == "open":
            w.look(me, [x.strip().strip('"') for x in on.split(";") if x.strip()])
            return "you will see it when you next look"
        if do == "dig":
            got = w.dig(me, on.lower(), units)
            return f"{short(got)} {on.lower()} came up: {w.about(on.lower())}"
        if do == "blend":
            name, k = w.blend(me, read(a["give"]).stuff, units, text)
            return f"it became {short(k)} {name}: {w.about(name)}"
        if do == "make":
            of = read(a["give"]).stuff
            if len(of) != 1:
                raise Refused("a thing is made of one stuff")
            n = w.make(me, on.lower(), *next(iter(of.items())))
            return f"thing {n} is made: {thing_told(w, w.things[n])}"
        if do == "run":
            w.run(me, number(on, "thing"), units)
            return "done, from tomorrow on"
        if do == "fuel":
            w.fuel(me, me if on.lower() in ("", "me", "mine", "myself", "my tank") else on, units)
            return "done"
        if do == "copies" and w.minds:
            w.copies(me, None if on.lower() in ("no", "nobody", "off") else units)
            return "done"
        if do == "dismiss":
            w.dismiss(me, on, str(a["to"]).strip())
            return "done"
        raise Refused(f"you cannot '{do}'")
    except Refused as e:
        return f"refused: {e}"
    except (ValueError, TypeError, KeyError, AttributeError) as e:
        return f"refused: this cannot be read ({type(e).__name__})"
