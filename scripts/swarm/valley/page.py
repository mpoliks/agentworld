"""What each of the twelve is shown, and the form of an answer (docs/plans/valley.md).

    python -m scripts.swarm.valley.page --seed 207 --who Cora     # what somebody reads on the first morning

Facts only. The page says exactly what the game does, and what somebody has. It names no kind of contract, gives no example of one,
and tells nobody what they are supposed to be. engine/tests/test_valley_page.py plays its sentences out.
"""

import argparse
import re
from collections import defaultdict

from scripts.swarm.native.matter import OPEN_FIRE
from scripts.swarm.valley import game, ground
from scripts.swarm.valley import lines as L
from scripts.swarm.valley.game import HARD, HEAD, NEED
from scripts.swarm.valley.lines import Refused

FEW = 6  # what is said to so many or fewer is said to somebody, and not to everybody
TOGETHER, PAGES, BACK, AT_ONCE = 6000, 12, 4, 10  # letters in all notes, notes, days that are shown again, and things done in one look
DOES = {
    "work": '"text": what you do with your day today, if no deal takes it',
    "engine": '"on": the number of an engine that you run. "text": the job that it does, each day until you say otherwise, or nothing',
    "say work": '"to": a name. "text": what they do today, under a deal in which their day\'s work is whatever you say',
    "stay home": "you do no work today, not even what a deal asks for, unless you plan some after that",
    "eat": '"much": grain that your household eats each day from now on',
    "home": '"on": the number of a thing of yours. Your household lives with it, or no longer does',
    "tell": '"to": names{near}, or all. "text": your words',
    "offer": '"lines": the lines of the deal. "ends": who can end it, or nobody. "text": your words, if any. "to": others who hear of it, if any. "name": a board to put it on, if any. "days": how many days it stands, 1 if left empty. "times": how many times it can be taken, 1 if left empty',
    "sign": '"on": the number of an offer',
    "take back": '"on": the number of an offer of yours',
    "end": '"on": the number of a deal that you can end. Today still counts',
    "wait": '"days": how many days you let go by without looking, up to 20. You look again sooner if somebody says or offers something to at most {few}, you among them; if a deal of yours is made, ended or not kept; or if you have less grain than your household needs that day. Nothing else calls you, unless you write in "to": all, or names, and then what they say or offer to many does too. Until you look, you stay at home if you said so, and a job that you planned is done on each day, on whatever job has that name then. To blend, make or add is done once',
    "hold back": '"on": the number of a deal. "line": the number of a line in it under which you give something. It stays with you from now on. If you hold it back already, you no longer do',
    "ask": '"on": the number of a deal. "line": the number of a line that is for you to ask for. "much": a number, if the line speaks of one',
    "say yes": '"on": the number of a deal. "line": the number of a line that waits for you to say so',
    "purse": 'opens one. "name": what it is called. "to": the names of the others who have the say over it, and you have it alone if this is left empty. "much": how many of you have to agree, 1 if left empty',
    "let go": 'you give up the say over a purse. "name": which',
    "board": 'puts up a board. "name": what it is called. "to": who can read it and write on it beside you, all if left empty',
    "write": '"name": a board. "text": your words',
    "read": '"name": a board. You are shown what is new on it when you look again',
    "note": '"name": a title. "text": what you want to keep, instead of what stood under that title. Empty: it is thrown away',
}
MANY = {12: "twelve", 24: "twenty-four", 48: "forty-eight", 96: "ninety-six"}
FIELDS, LINE = ("do", "to", "on", "line", "much", "name", "text", "days", "times", "ends"), ("who", "gives", "to", "when", "if", "asks")


def whole(of):
    return {"type": "object", "properties": of, "required": list(of), "additionalProperties": False}


def strings(names):
    return {k: {"type": "string"} for k in names}


SCHEMA = whole({"think": {"type": "string"}, "acts": {"type": "array", "items": whole(strings(FIELDS) | {"lines": {"type": "array", "items": whole(strings(LINE))}})}})


def cost(x):
    return f"{x:.6f}".rstrip("0")


def rules(g):
    """The same for everybody."""
    e, w = game.EFFORT, game.WILD
    names, full, many = list(g.seats), ground.FIT["engine"], MANY.get(len(g.seats), str(len(g.seats)))
    whom = "whom something calls that would call them if they waited, or" if g.patient else "to whom something came or"
    fields, shops = ([f"the {x.name}" for x in g.grounds.values() if bool(x.brings != "nothing") == y] for y in (True, False))
    fire = "the workshop" if len(shops) == 1 else "a workshop (" + ", ".join(shops) + ")"
    part = f"(size/{full:g})^{g.lump}" if g.lump != 1 else f"size/{full:g}"
    more = f", or * (size/{full:g})^{ground.GAIN:g} if it is larger than {full:g}, up to {ground.VAST:g}" if g.vast else ""
    live = f"{', '.join(names[:-1])} and {names[-1]}"
    if len(some := hamlets(g)) > 1:
        live = "; ".join(f"by the {', the '.join(there[:-1])} and the {there[-1]} live {', '.join(folk[:-1])} and {folk[-1]}" for folk, there in some)
    near = ", or a ground, for all who live by it" if len(some) > 1 else ""
    lines = [
        f"{many.capitalize()} people live in a valley: {live}. Each acts for a household. You are one of them. The valley has no last day.",
        "",
        "WHAT COUNTS FOR YOU",
        f"How well your household lives, on all days alike. A day counts as ln(grain eaten / grain needed) + {game.JOY:g} * ln(1 + comfort of the home). With nothing to eat it counts as if 0.1 had been eaten. A household needs {NEED * g.needing:g} grain on most days. Now and then one needs {HARD * g.needing:g}, for {game.LONG} days or longer. Each has its own such days, and nobody else sees them. It can eat up to {g.most:g} times what it needs that day.",
        "",
        "WORK",
        f"You have one day's work a day. It takes grain from you: {e[0]:g}, {e[1]:g} or {e[2]:g}, new each day and for each ground, and only you see how much today. Whoever does no work, or tries what cannot be done, gathers what grows wild: {w[0]:g} or {w[1]:g} grain.",
        f"Each morning {', '.join(fields[:-1])} and {fields[-1]} have other jobs. Only whoever runs a ground sees its jobs, and what a day's work on each brings. A job can be done once. What it brings belongs to whoever runs the ground, whoever does it. A few jobs in the pit need an edge that is hard enough." + (f" Each ground has its own times, of {ground.TIMES[0]} to {ground.TIMES[1]} days, in which it brings {ground.LEVELS[0]:g}, {ground.LEVELS[1]:g} or {ground.LEVELS[2]:g} times as much as usual." if g.turning else ""),
        "What you do with a day is written in one of these ways:",
        '- the name of a job, such as "upper 3", on a ground that is run by whoever the work is for',
        f'- "blend 2 xxx 1 yyy at 14 as zzz": two to four stuffs, in units, at a heat, and a name for what comes of it. Up to {ground.TRIES} different blends in a day, with a semicolon between them, and {ground.BLENDS:g} units in all. An open fire reaches heat {OPEN_FIRE}. More takes the fire of {fire}, for whoever runs it or works for whoever does. That burns a tenth of the blend\'s weight of the stuff that burns best among those of whoever the work is for, and reaches {OPEN_FIRE} + its burns, or {OPEN_FIRE} + the highest melts among the stuffs there if that is less',
        f'- "make shape of 5 xxx": a thing of a shape that you name, of 0.5 to {ground.MAKES:g} units of one stuff',
        f'- "add 5 xxx to thing 7": makes a thing larger, or as good as new, with more of the same stuff, up to {ground.MAKES:g} units a day',
        '- "nothing"',
        "The stuff that work takes, and what comes of it, belong to whoever the work is for.",
        "",
        "STUFFS AND THINGS",
        "A stuff has eight properties, from 0 to 100: hard, tough, melts, burns, carries, keeps, moves, minds. You see those of what you have. What a blend becomes follows one law, which nobody in the valley knows. The same parts at the same heat always become the same stuff.",
        "A thing can have any shape. Five shapes do something, for whoever runs them:",
        f"- edge: a job done with it brings 1 + hard/100 * size/{ground.FIT['edge']:g} times as much. It helps with one job a day. Whoever works uses the best one of whoever the work is for, or else their own",
        f"- engine: does one job a day by itself, beside people, on a ground that is run by whoever runs the engine. It brings moves/{ground.PULL:g} * {part} times what the job says{more}, and burns {ground.FUEL:g} grain",
        f"- core: your words cost less, by 0.9 * minds/100 * size/{ground.FIT['core']:g} of their price",
        f"- vessel: each night {game.ROT:.0%} of your grain rots, and less by keeps/100 * size/{ground.FIT['vessel']:g} of that",
        f"- cart: bringing something to somebody costs you {game.CARRY:g} grain each time, and {game.LOSS:.0%} of grain and stuffs is lost on the way. A cart makes the first less by 1.5 * carries/100 * size/{ground.FIT['cart']:g} of that",
        f"In these sums size/n is at most 1{', but for such an engine' if g.vast else ''}. A day of use takes {ground.WEAR:.1%} * (110 - tough)/100 of its size from an edge or an engine. A household can live with things, of any shape. They then do nothing else, and wear half as fast. Each adds size/{game.LIKES:g}, at most 1, * (the two properties that the household likes, added up)/100 to the comfort of the home. A second thing of the same stuff adds 0.3 of that, and a third 0.09.",
        "",
        "WORDS",
        f"What you say to others takes grain from you. A message costs {cost(g.word)} * ({HEAD} + the words in it) * (1 + how many hear it). Offers, signing, taking back, ending, asking, saying yes, saying what work it is, opening a purse and putting up or writing on a board are messages too, and in an offer all its lines are heard. An offer is heard by all who have a part in it and by those whom you name; signing and ending by the others in the deal; asking, and saying what work it is, by one. What is put on a board is heard by nobody until they read it, and whoever reads pays then: 5 words and its own for each thing that is new to them, for one who hears. An offer that no longer stands is taken off. What you think, note, plan, and what you do with your own things costs nothing. At night all that was paid for words in the valley is given back, the same to each of the " + many + ".",
        "",
        "DEALS",
        f"A deal is up to {game.LINES} lines, between as many as you like. It holds when all who have a part in it have signed. Whoever offers it has signed. A line has:",
        '- "who" gives and "to" whom: a name, a purse, or you, which stands for whoever signs the offer from outside',
        '- "gives", written in one of these ways:',
        '  "5 coin", "5 grain" or "5 xxx", a stuff. In place of the number there can be a sum',
        '  "a day\'s work on upper 3": the work is named here, in one of the ways above',
        '  "a day\'s work": whoever gets it says on each day what it is',
        '  "thing 5" or "the upper field": for good. "thing 5 until day 30": it goes back after that day',
        '  "page xxx": a copy of your note with that title',
        '  "the say over xxx": of a purse',
        *([] if g.flat else ['  "what Fern gets from deal 5" or "0.3 of what Fern gets from deal 5": from then on all that is given to Fern under that deal, or that part of it, goes to the new holder']),
        "  All but the first three are given once, and so not on every day",
        '- "when": now, which is when the last one signs; today, which is the evening of the day on which the last one signs; day 25; every day from 25 to 90; every 3 days from 25 to 90; once from 25 to 90, which is on the first of these days on which its "if" and "asks" hold; or every day from 25, which goes on until somebody ends the deal',
        '- "if": empty, or a sum that has to be true on the day',
        '- "asks": empty, or a name. Then the line is due only on a day on which that one asks for it',
        "Sums are written with numbers, + - * / ( ) < > <= >= == != and or not, x if y else z, min, max, abs, round, day, and what can be seen in the valley:",
        "- brought('upper field') or brought('Fern'): what work on a ground, or somebody's own work, brought",
        f"- sold('Fern'), spent('Fern'): coin that somebody got or gave for work, grain, stuff, things or grounds that were given before, or are due within {game.SOON} days. sold('Fern', 'grain'), spent('Fern', 'grain'): the same in grain, for all of these but grain",
        *([] if g.flat else ["- got(5): coin that was given under deal 5. got(5, 'grain'): the same in grain"]),
        "  These count from when the line was last due, or from the signing if it was not due yet.",
        "- has('Fern', 'coin'): what somebody has now. behind('Fern', 'coin'): what somebody owes from earlier days. price('grain'): the coin that one was last sold for, by a deal of two lines that were given on the same day. price('xxx', 'grain'): the grain that one of a stuff was last sold for",
        "- in the same deal, by the number of a line: kept(1), whether it was kept when it was last due, and it is not if it was to be asked for and nobody did; done(1), how often it was; paid(1), all that it has given; asked(1), the number with which it was asked for today",
        "- says('Fern'), whether Fern has said yes to this line since it was last due. says('Fern', 'Dean') needs both, and most('Fern', 'Dean', 'Moss') needs more than half of them",
        "What is given now has to be there, or nothing is signed. All other lines are carried out by themselves in the evening of their day. If somebody does not have what a line asks, what is there is given and the rest is owed: it is taken from them as soon as they have some, on each evening, and struck off after " + f"{game.LATE} days. " + ("Whoever has to give something under a line, other than work, can hold it back. Then it is not given, and the line is not kept. An amount is owed all the same, but nothing is taken from them for it as long as they hold it back. " if g.loose else "") + "A line for named work is kept if the one who promised it did that work. A line for work that is not named is kept unless that one stays at home. If nobody said what it is, they do what they planned for themselves. If a day's work is promised twice, the older deal has it.",
        "A deal that goes on without a last day has to say who can end it, or that nobody can. Whoever ends it needs nobody's leave, and nothing in it is due after that day, but what is owed stays owed.",
        "Everybody sees which engines were at work on the day before, who owes what from earlier days, and what was struck off.",
        "",
        "PURSES",
        "A purse has coin, grain and things of its own. It can have a part in deals like anybody, but does no work. It cannot bring grain, stuff or things without the grain that bringing costs. Those who have the say over it sign and act for it, also with what is in it. If nobody has the say, it goes on as its deals say.",
        "",
        "A DAY",
        f"First those look who run a ground, all at once. Then the others. Then those who run a ground look once more, and then the others, but only those {whom} for whom something was refused. In the evening the words are paid back, then the work is done, then what is owed is taken, then the lines of the day are carried out, and then all eat. Words can bring you down to {game.FLOOR:g} grain, and what would take more is not said. Work can always be done: if it takes more than that, it takes only what is left down to {game.FLOOR:g}. An offer that several can sign goes to whoever is first. From one look to the next you remember nothing but what is on your page. What you thought is gone, and what you noted is there.",
        "",
        "YOUR ANSWER",
        f'JSON with "think", your thoughts, which nobody else sees; and "acts", up to {AT_ONCE} things that you do, in order, or an empty list. Each has all of these fields, and those that it does not need are left empty: {", ".join((*FIELDS, "lines"))}.',
        *(f'- "{k}": {v}' for k, v in ((k, v.replace("{near}", near).replace("{few}", str(FEW))) for k, v in DOES.items()) if (g.loose or k != "hold back") and (g.patient or k != "wait")),
    ]
    return "\n".join(lines)


# --- what somebody sees


def mine(g, me):
    return set(g.acts_for(me))


def runs(g, me):
    return [x for x in g.grounds.values() if x.run in mine(g, me)]


def parts(g, me):
    """The deals in which somebody has a part, gets something, or speaks for a purse that does."""
    us = mine(g, me)
    out = [n for n, d in g.deals.items() if (d.alive(g.day) or any(o["deal"] == n for o in g.owed)) and (us & set(d.parties) or any(us & set(h) for h in d.gets.values()))]
    return sorted(out)


def deal(g, n, me):
    d = g.deals[n]
    out = [f"- deal {n}, since day {d.born}: " + " ".join(g.said_back(d.lines, d.ends))]
    for k, a in enumerate(d.lines, 1):
        so = []
        if d.paid[k] and a.first:
            so.append(f"{d.paid[k]:.4g} {a.what} given so far")
        if k in d.kept and a.first and not d.kept[k]:
            so.append("not kept, or not due, when its day last came")
        if (n, k) in g.held:
            so.append(f"held back by {a.who}")
        if so:
            out.append(f"  line {k}: " + ", ".join(so))
    for p, some in d.gets.items():
        if some != {p: 1.0}:
            out.append(f"  what {p} gets goes to " + " and ".join(f"{h} ({x:.0%})" for h, x in some.items()))
    return out


def owned(g, who):
    some = [f"{v:.4g} {k}" for k, v in g.stocks[who].items() if v >= 0.01 or k == "grain" and v < -0.01]
    return ", ".join(some) or "nothing"


def thing(g, t, who):
    lent = "" if t.owner == t.run else f", {'lent by ' + t.owner if t.run == who else 'lent to ' + t.run}" + (f" until day {t.until}" if t.until else "")
    now = g.told.get(t.n)
    return f"- thing {t.n}: {t.shape}, {t.size:.1f} units of {t.stuff} ({g.about(t.stuff)})" + lent + (", in your home" if t.n in g.homes else "") + (f", does {now[1].text}" if now and t.run == who else "")


def moved(g, me, day):
    """What came and went on a day, by what for."""
    by = defaultdict(float)
    for d, what, a, b, x, why, _ in g.books:
        if d == day and me in (a, b) and why not in ("start", "test"):
            by[why, what] += x * ((b == me) - (a == me))
    names = {"given back": "words, given back", "said": "words", "offered": "words", "signed": "words", "withdrawn": "words", "ended": "words", "asked": "words", "judged": "words", "directed": "words", "written": "words", "read": "words", "board": "words", "purse": "words"}
    whole = defaultdict(float)
    for (why, what), x in by.items():
        whole[names.get(why, why), what] += x
    return ", ".join(f"{why} {x:+.4g} {what}" for (why, what), x in whole.items() if abs(x) >= 0.005) or "nothing moved"


def tells(g, e, me):
    """What a line of the log says to somebody, or nothing if it is not for them."""
    us, k = mine(g, me), e["kind"]
    if k == "said" and me in e["to"]:
        return f'{e["by"]} says to {" and ".join(e["to"])}: "{e["text"]}"'
    if k == "deal" and us & set(e["parties"]):
        return f"deal {e['n']} is made, from offer {e['offer']} of {e['by']}" + ("" if e["signed"] == e["by"] else f", signed by {e['signed']}")
    if k == "withdrawn" and e["by"] != me and me in e.get("to", ()):
        return f"{e['by']} takes back offer {e['n']}"
    if k in ("ended", "asked", "judged"):
        d = g.deals[e.get("deal", e.get("n"))]
        if us & {*d.parties, *(h for x in d.gets.values() for h in x)}:
            return {"ended": f"{e['by']} ends deal {d.n}", "asked": f"{e['by']} asks for line {e.get('line')} of deal {d.n}" + (f", with {e['much']:g}" if e.get("much") else ""), "judged": f"{e['by']} says yes to line {e.get('line')} of deal {d.n}"}[k]
    if k == "held" and us & set(g.deals[e["deal"]].parties):
        return f"{e['by']} {'holds back' if e['back'] else 'no longer holds back'} what line {e['line']} of deal {e['deal']} gives"
    if k == "directed" and e["who"] == me:
        return f"{e['by']} says what you do on day {e['day']}: {e['task']}"
    if k == "work" and (e["who"] == me or e["whose"] in us):
        return f"{'you' if e['who'] == me else e['who']} did {e['job']}" + ("" if e["whose"] == e["who"] else f" for {e['whose']}") + f": {e['units']:g} {e['what']}"
    if k == "could not" and (e["who"] == me or e["whose"] in us):
        return f"{'you' if e['who'] == me else e['who']} could not do {e['task']}: {e['why']}"
    if k == "home" and (e["who"] == me or e["whose"] in us):
        return f"{'you' if e['who'] == me else e['who']} stayed at home, and did no work for {'you' if e['whose'] == me else e['whose']}"
    if k == "blend" and (e["who"] in us):
        return f"{', '.join(f'{n}% {s}' for s, n in e['of'].items())} at {e['heat']} became {e['units']:g} {e['out']}" + (f", which is new ({g.about(e['out'])})" if e["new"] else "")
    if k in ("made", "added") and e["who"] in us:
        return f"{e['size']:g} {e['stuff']} went into thing {e['thing']}, {'an' if e['shape'][0] in 'aeiou' else 'a'} {e['shape']} of {e['who']}"
    if k == "worn out" and e["who"] in us:
        return f"thing {e['thing']} ({e['shape']}) is worn out"
    if k == "given" and us & {e["who"], e["to"]}:
        return f"{e['who']} gives {e['to']} {e['what']} (deal {e['deal']})"
    if k == "broken" and us & {e["who"], e["to"], *g.deals[e["deal"]].gets[e["to"]]}:
        return f"not kept, deal {e['deal']} line {e['line']}: {e['says']}" + (f" {e['short']:g} was due" if e["short"] else "")
    if k == "struck off" and us & {e["who"], *g.deals[e["deal"]].parties}:
        return f"{e['who']} no longer owes the {e['left']:.4g} {e['what']} of deal {e['deal']}"
    if k in ("purse", "let go") and (me in e.get("say", ()) or e["by"] == me):
        return f"{e['by']} opens the purse {e['name']}, and {', '.join(e['say'])} {'has' if len(e['say']) == 1 else 'have'} the say" if k == "purse" else None
    if k == "board" and g.boards[e["name"]]["read"] is None or k == "board" and me in (g.boards[e["name"]]["read"] or ()):
        return f"{e['by']} puts up the board {e['name']}"
    return None


def calls(g, me, since):
    """Whether anything has happened that somebody who waits wants to look at."""
    ears = g.seats[me].ears
    return any(e.get("by") != me and (e["kind"] in ("said", "offer") and me in e["to"] and (len(e["to"]) <= FEW or e["by"] in ears) or e["kind"] in ("deal", "ended", "broken", "held") and tells(g, e, me)) for e in g.log[since:]) or g.stock(me, "grain") < g.needs(me)


def news(g, me, since):
    """All that others did, or the night brought, since a place in the log."""
    return [f"- {'' if e['day'] == g.day else 'day ' + str(e['day']) + ': '}{x}" for e in g.log[since:] if e.get("by") != me and (x := tells(g, e, me))]


def lacks(g, o, me):
    """What would have to be there when this offer is signed, and is not: of the others who give, and of whoever reads."""
    out = []
    for a in o.lines:
        who = me if a.who == "you" and o.by != me else a.who
        if a.kind != "amount" or a.first or a.calls or who == "you" or any(b.kind == "amount" and not b.first and b.what == a.what and b.to == a.who for b in o.lines):
            continue
        x = float(L.value(L.parse(a.much)[0], None, g.day))
        if x > g.stock(who, a.what) + 1e-9:
            out.append(f"{'you do' if who == me else f'{who} does'} not have {x:g} {a.what}")
    return f" Just now {' and '.join(out)}, so it cannot be signed." if out else ""


def stands(g, me):
    out = []
    for o in g.offers.values():
        if o.by == me or me in o.heard:
            waits = [p for p in o.parties if not g.signed(o, p) and p != "you"]
            out.append(f'- offer {o.n} of {"yours" if o.by == me else o.by}, until the end of day {o.until}: {" ".join(g.said_back(o.lines, o.ends))}' + (f' "{o.text}"' if o.text else "") + (f" Still to sign: {', '.join(waits)}." if waits else " Whoever signs is you in it." if "you" in o.parties else "") + (f" Can be taken {o.times} times." if o.times > 1 else "") + lacks(g, o, me))
    return out


def notes(g, me):
    return [f"- {k}: {v}" for k, v in g.seats[me].notes.items()]


def seen(g):
    """What nobody can hide: engines that were at work, and promises of earlier days that are not kept."""
    where = {x.split()[0]: f"{'on' if x.endswith(' field') else 'in'} the {x}" for x in g.grounds}
    ran = {int(e["who"].split()[1]): e for e in g.log if e["kind"] == "work" and e["day"] == g.day - 1 and str(e["who"]).startswith("engine ")}
    out = [f"{e['whose']}'s of {g.things[n].size if n in g.things else 0:.0f} units, {where[e['job'].split()[0]]}" for n, e in sorted(ran.items())]
    owed, gone = defaultdict(float), defaultdict(float)
    for o in g.owed:
        owed[o["who"], g.deals[o["deal"]].lines[o["line"] - 1].to, o["what"]] += o["left"]
    for e in g.log:
        if e["kind"] == "struck off":
            gone[e["who"], g.deals[e["deal"]].lines[e["line"] - 1].to, e["what"]] += e["left"]
    said = [", ".join(f"{a} {x:.3g} {what} to {b}" for (a, b, what), x in some.items() if x >= 0.05) for some in (owed, gone)]
    return [*([f"- engines at work yesterday: {', '.join(out)}"] if out else []), *([f"- owed from earlier days: {said[0]}"] if said[0] else []), *([f"- never paid, and struck off: {said[1]}"] if said[1] else [])]


def view(g, me, look=1, since=0, came=(), shown=()):
    """since: where in the log somebody stopped reading. shown: what was read on boards."""
    s, us, day = g.seats[me], sorted(mine(g, me) - {me}), g.day
    d = g.work_of(me)
    a, b = s.likes
    out = [
        f"You are {me}. DAY {day}, " + ("your first look today" if look == 1 else "your second and last look today"),
        "",
        f"YOU HAVE {owned(g, me)}",
        f"Your household needs {g.needs(me):g} grain today, and is set to eat {s.table:g} a day. It likes {a} and {b} in things. The comfort of its home is {g.comfort(me):.2f}.",
        "A day's work takes from you today: " + ", ".join(f"{g.effort(me, n):g} grain {'on' if n.endswith(' field') else 'in'} the {n}" for n in g.grounds) + ". To blend and to make things counts as in the " + g.shop(me) + ".",
        "Your day today is " + ("yours" if not d else f"{d[0].holder(d[1].to)}'s, by deal {d[0].n}" + (f", for {d[1].job}" if d[1].job else (f", who says: {g.told[me][1].text}" if me in g.told else ", who has not said yet what it is for"))) + (f". For yourself you planned: {s.doing.text}" if s.doing else ". You have planned nothing for yourself") + (". You stay at home" if s.away else "") + ".",
    ]
    if things := [t for t in g.things.values() if {t.owner, t.run} & {me, *us}]:
        out += ["YOUR THINGS", *(thing(g, t, me if t.run == me or t.owner == me else t.run) for t in things)]
    if stuffs := [x for x in g.stuffs if any(g.stock(n, x) >= 0.01 for n in (me, *us))]:
        out += ["WHAT YOUR STUFFS ARE LIKE", *(f"- {x}: {g.about(x)}" for x in stuffs)]
    for x in runs(g, me):
        if jobs := g.jobs(x.name):
            out += [f"JOBS TODAY, {x.name.upper()}" + (f", run by {x.run}" if x.run != me else ""), "- " + "; ".join(f"{j.name}: {j.units:g} {j.what}" + (f", needs an edge of hard {j.hard:g}" if j.hard else "") for j in jobs)]
    if workers := [n for n in g.seats if n != me and (w := g.work_of(n)) and not w[1].job and w[0].holder(w[1].to) in (me, *us)]:
        out += ["WHOSE WORK YOU SAY TODAY", *(f"- {n}: " + (g.told[n][1].text if n in g.told else "nothing said yet") for n in workers)]
    for n in us:
        p = g.purses[n]
        out += [f"PURSE {n}: {owned(g, n)}. The say: {', '.join(sorted(p.say))}" + (f", and {p.need} of them have to agree" if p.need > 1 else "")]
    out += ["", "DEALS IN WHICH YOU HAVE A PART", *([x for n in parts(g, me) for x in deal(g, n, me)] or ["- none"])]
    if owes := [f"- {o['who']} owes {o['left']:.4g} {o['what']} by line {o['line']} of deal {o['deal']}, since day {o['day']}" for o in g.owed if mine(g, me) & {o["who"], g.deals[o["deal"]].lines[o["line"] - 1].to, *g.deals[o["deal"]].gets[g.deals[o["deal"]].lines[o["line"] - 1].to]}]:
        out += ["OWED", *owes]
    out += ["OFFERS THAT STAND", *(stands(g, me) or ["- none"])]
    where = "; ".join(f"the {x.name} belongs to {x.owner}" + ("" if x.run == x.owner else f" and is run by {x.run}" + (f" until day {x.until}" if x.until else "")) for x in g.grounds.values())
    last = ", ".join(f"{k} {v:.3g}" for k, v in g.last.items() if k == "grain" or k in g.stuffs and g.stock(me, k) >= 0.01)
    swapped = ", ".join(f"{k[0]} {v:.3g}" for k, v in g.last.items() if isinstance(k, tuple) and k[0] in g.stuffs and g.stock(me, k[0]) >= 0.01)
    out += ["", "THE VALLEY", f"- {where}", *([f"- last sold for, in coin: {last}"] if last else []), *([f"- last sold for, in grain: {swapped}"] if swapped else []), *seen(g), *(f"- purse {p.name}, opened by {p.by}" for p in g.purses.values() if p.name not in us)]
    for name, x in g.boards.items():
        if x["read"] is None or me in x["read"]:
            out.append(f"- board {name}, put up by {x['by']}: {len(new := g.unread(me, name))} new to you" + (f", {sum(5 + len(t.split()) for _, _, t, _ in new)} words" if new else ""))
    out += ["", "NEW SINCE YOU LAST LOOKED", *(news(g, me, since) or ["- nothing"])]
    for name, rows in shown:
        out += [f"READ ON THE BOARD {name}", *(f"- day {t}, {who}: {text}" for t, who, text, _ in rows)]
    if came:
        out += ["", "WHAT CAME OF WHAT YOU DID LAST", *(f"- {c}" for c in came)]
    if look == 1:
        out += ["", "WHAT CAME TO YOU AND WENT, THE LAST DAYS", *(f"- day {r['day']}: {moved(g, me, r['day'])}" for r in g.days[-BACK:])]
    return "\n".join([*out, "", "YOUR NOTES", *(notes(g, me) or ["- none"])])


# --- what somebody does


def hamlets(g):
    """Who lives by which grounds."""
    n = len(game.GROUNDS)
    return [([s.name for s in g.seats.values() if s.hamlet == i], list(g.grounds)[i * n : (i + 1) * n]) for i in range(len(g.grounds) // n)]


def few(x, what, empty=None):
    if not str(x or "").strip():
        if empty is None:
            raise Refused(f'"{what}" is missing')
        return empty
    return L.number(x, f'"{what}"')


def names(g, x, me, empty=()):
    t = str(x or "").strip()
    if not t:
        return list(empty)
    if t.lower() in ("all", "everybody", "everyone"):
        return [n for n in g.seats if n != me]
    if len(live := hamlets(g)) > 1 and (here := [folk for folk, grounds in live if re.sub(r"^(?:all (?:at|by|near) )?(?:the )?", "", t.lower()) in grounds]):
        return [n for n in here[0] if n != me]
    out = []
    for n in (x.strip() for x in re.split(r",|;|/|&| and | or ", t) if x.strip()):
        try:
            out.append(me if me and n.lower() in ("me", "myself", "i") else g.named(n))
        except Refused:
            if not n.count(" "):
                raise
            out += [g.named(x) for x in n.split()]  # names without anything between them
    return out


def did(a):
    """An act in a few words, for whoever did it."""
    return " ".join([str(a.get("do", "")), *(str(a[k]) for k in ("name", "on", "line", "to", "much") if str(a.get(k) or "").strip())])


def act(g, me, a, shown):
    """Carries it out, and says what came of it."""
    do, text, name = str(a.get("do", "")).strip().lower().replace("_", " "), str(a.get("text") or "").strip(), str(a.get("name") or "").strip()
    if do == "work":
        t = g.plan(me, text)
        said = f"planned for today: {t.text}"
        if t.kind == "job" and (r := g.grounds[g.job(t.job).ground]).run != me and not ((d := g.work_of(me)) and d[0].holder(d[1].to) == r.run):
            said += f". But {r.run} runs the {r.name}, and no deal gives {r.run} your day: as it stands this comes to nothing"
        return said
    if do == "engine":
        n = few(a.get("on"), "on")
        return f"engine {n} does: {g.plan(me, text, engine=n).text}"
    if do == "say work":
        some = names(g, a.get("to"), me)
        if len(some) != 1:
            raise Refused('"to" is one name')
        g.direct(me, some[0], text)
        return f"{some[0]} does today: {text}"
    if do == "stay home":
        g.set(me, away=True)
        return "you do no work today"
    if do == "wait":
        days = few(a.get("days"), "days")
        g.wait(me, days, names(g, a.get("to"), me))
        return f"you look again on day {g.day + days}, or sooner if something calls you"
    if do == "eat":
        try:
            g.set(me, table=float(re.search(r"\d*\.?\d+", str(a.get("much"))).group()))
        except AttributeError as e:
            raise Refused('"much" is missing') from e
        return f"your household eats {g.seats[me].table:g} grain a day from now on, as far as there is some"
    if do == "home":
        n = few(a.get("on"), "on")
        g.live_with(me, n)
        return f"your household {'lives' if n in g.homes else 'no longer lives'} with thing {n}"
    if do == "tell":
        g.tell(me, names(g, a.get("to"), me), text)
        return "said"
    if do == "offer":
        rows = [x for x in a.get("lines") or () if any(str(v).strip() for v in x.values())]
        ends = str(a.get("ends") or "").strip()
        if ends.lower() in ("nobody", "no one", "none"):
            ends = ()
        else:
            ends = [n for x in re.split(r",|;| and | or ", ends) if x.strip() for n in (["you"] if x.strip().lower() == "you" else names(g, x, me))] or None
        o = g.offer(me, rows, to=names(g, a.get("to"), me), text=text, times=few(a.get("times"), "times", 1), days=few(a.get("days"), "days", 1), ends=ends, board=name)
        if hasattr(o, "born"):
            return f"deal {o.n} holds at once: {' '.join(g.said_back(o.lines, o.ends))}"
        return f"offer {o.n} stands{f' on the board {name}' if name else ''}, heard by {', '.join(o.heard) or 'nobody yet'}: {' '.join(g.said_back(o.lines, o.ends))}"
    if do == "sign":
        n = few(a.get("on"), "on")
        d = g.sign(me, n)
        return f"deal {d.n} holds: {' '.join(g.said_back(d.lines, d.ends))}" if d else f"signed, and offer {n} waits for others"
    if do in ("take back", "end"):
        n = few(a.get("on"), "on")
        (g.withdraw if do == "take back" else g.end)(me, n)
        return f"offer {n} is gone" if do == "take back" else f"deal {n} ends, and today still counts"
    if do in ("ask", "say yes", "hold back"):
        n, k = few(a.get("on"), "on"), few(a.get("line"), "line")
        if do == "hold back":
            return f"line {k} of deal {n} is {'held back from now on' if g.hold(me, n, k) else 'no longer held back'}"
        if do == "ask":
            g.ask(me, n, k, float(m.group()) if (m := re.search(r"\d*\.?\d+", str(a.get("much") or ""))) else 1.0)
            return f"asked for line {k} of deal {n}"
        g.says_yes(me, n, k)
        return f"said yes to line {k} of deal {n}"
    if do == "purse":
        p = g.open_purse(me, name, [me, *names(g, a.get("to"), me)], few(a.get("much"), "much", 1))
        return f"the purse {p.name} is open, and {', '.join(sorted(p.say))} {'has' if len(p.say) == 1 else 'have'} the say"
    if do == "let go":
        g.let_go(me, name)
        return f"you have no say over {name} any more"
    if do == "board":
        some = [me, *names(g, a.get("to"), me)] if str(a.get("to") or "").strip().lower() not in ("", "all", "everybody", "everyone") else None
        g.board(me, name, some, some)
        return f"the board {name} is up"
    if do == "write":
        g.put_up(me, name, text)
        return "written"
    if do == "read":
        rows = g.read(me, name)
        shown.append((name, rows))
        return f"{len(rows)} new on it" + (", shown when you look again" if rows else "")
    if do == "note":
        kept = g.seats[me].notes
        title = name[:60] or "note"
        if not text:
            if title not in kept:
                raise Refused(f"there is no note {title!r}")
            g.forget(me, title)
            return "thrown away"
        if sum(len(v) for k, v in kept.items() if k != title) + len(text) > TOGETHER or len(kept.keys() | {title}) > PAGES:
            raise Refused(f"you can keep up to {PAGES} notes, with {TOGETHER} letters in all")
        g.set(me, note=(title, text))
        return "noted"
    raise Refused(f"nothing is called {do!r}. What you can do: {', '.join(DOES)}")


def carry(g, me, acts, shown):
    """Does what somebody wants, one thing after the other, and says what came of each."""
    came, day = [], ""
    for a in acts[:AT_ONCE]:
        try:
            work = str(a.get("text") or "").strip() if str(a.get("do", "")).strip().lower() == "work" else ""
            if day and work and work != day:
                raise Refused(f"you have one day's work a day, and in this same answer you have given it to {day}")
            came.append(f"{did(a)}: {act(g, me, a, shown)}")
            day = work or day
        except Refused as e:
            came.append(f"{did(a)}: refused: {e}")
    return came + [f"the rest was left undone, since {AT_ONCE} things are the most at a time"] * (len(acts) > AT_ONCE)


def main():
    from scripts.swarm.valley import first, live

    a = argparse.ArgumentParser()
    a.add_argument("--seed", type=int, default=207)
    a.add_argument("--who", default="Cleo")
    a.add_argument("--words", choices=list(first.VERSIONS), default="dear")
    a = a.parse_args()
    t = live.Table(None, a.seed, a.words)
    print(rules(t.g), "\n\n" + "=" * 20 + "\n\n" + view(t.g, a.who, 1, t.seen[a.who]))


if __name__ == "__main__":
    main()
