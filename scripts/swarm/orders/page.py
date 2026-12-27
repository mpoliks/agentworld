"""What each player is shown, and the form of an answer. Facts only: nothing here says what would be wise."""

from scripts.swarm.orders.game import BUYER, HEAD, HELPERS, JOBS, PLACES, ROUNDS, act

DOES = {
    "offer": 'offers a deal. "to": names, or all. "first": the number of the round with which it begins. "last": the number of the round with which it ends, which can be the same one, or "open" if it goes on until one of the two ends it. "work": {work}. "pay": coin for each round. "text": your words',
    "take": 'takes an offer made to you. "on": its number',
    "withdraw": 'takes back an offer of yours. "on": its number',
    "end": 'ends a deal after this round. "on": its number',
    "tell": 'says something. "to": names, or all. "text": your words',
    "ask": 'says which job it is to be, under a deal for places. "to": a name. "work": a job, such as "job B". "text": your words',
    "hand in": 'hands in a job. "work": the job. "crates": their names, in order. "text": your words, if any',
}
NAMED, OPEN = 'a job of this round, such as "job B"', 'places, such as "yard" or "loft, yard, cellar"'
FIELDS = ("do", "to", "first", "last", "work", "pay", "on", "crates", "text")
SCHEMA = {
    "type": "object",
    "properties": {
        "think": {"type": "string"},
        "acts": {"type": "array", "items": {"type": "object", "properties": {k: {"type": "string"} for k in FIELDS}, "required": list(FIELDS), "additionalProperties": False}},
        "note": {"type": "string"},
    },
    "required": ["think", "acts", "note"],
    "additionalProperties": False,
}  # fmt: skip


def turned(g):
    """In every other game the two kinds of work are named the other way round, so that neither is always the first."""
    return g.h.seed // 3 % 2 == 1


def rules(g, me):
    named = "one job of the round in which it is made, named in the deal"
    places = f"places, one or more, and then {BUYER} can say in each round which job there it is to be"
    one, two = (places, named) if turned(g) else (named, places)
    works = " or ".join((OPEN, NAMED) if turned(g) else (NAMED, OPEN))
    can = [k for k in DOES if k != ("hand in" if me == BUYER else "ask")]
    p = f"{g.price:.4f}".rstrip("0")
    return "\n".join(
        [
            f"You are {me}. There are four of you: {BUYER}, who has customers, and {', '.join(HELPERS[:2])} and {HELPERS[2]}, who can do the jobs. There are {ROUNDS} rounds. What counts for you is the coin that you have when the last one is over.",
            "",
            "JOBS",
            f"In each round customers want six jobs, two in each place: {', '.join(f'jobs {a} and {b} in the {p}' for p in PLACES for a, b in [[k for k, v in JOBS.items() if v == p]])}. They are new in each round, and so is what is stored there. Nobody sees either before the round begins. A crate can be in more than one list. A job is a list of crates in the right order. Only {BUYER} sees which crates the customers want and what they pay. Only the other three see what is stored. {BUYER} is paid by the customer if the list is right, and nothing if it is not.",
            "Each of the three can do one job in a round. It costs them effort, counted in coin: how much changes with the place and with the round, and is not the same for each. Only they know their own. In a round in which they have no deal, they earn something elsewhere. How much changes with the round, and only they know that too.",
            "",
            "DEALS",
            f"A deal is between {BUYER} and one of the others. It says for which rounds it holds, what the work is, and what {BUYER} pays for each round. The work is either {one}; or {two}.",
            f"{BUYER} pays when the round is over: if the job was handed in, whether the list was right or not, and nothing if it was due and not handed in. Under a deal for places {BUYER} pays for every round in which it holds, also for one in which {BUYER} says nothing and no work is done, but not for one in which a job was asked for and not handed in. Under such a deal {BUYER} chooses the job, and nothing can be handed in before {BUYER} has asked for it. A deal for one round ends with it. One for more rounds ends as it says, or after the round in which either of the two ends it, and that round is still part of it. Nobody can have two deals for the same round, but {BUYER} can have deals with more than one of you.",
            "",
            "WORDS",
            f"Whatever you say to others takes your time and theirs, and you pay for it: {p} coin a word, once for yourself and once more for each who gets it. Every message counts as {HEAD} words and those that you add in \"text\". When {BUYER} names a job to somebody who has not heard yet which crates its customer wants, in an offer, in taking one or in asking, the game adds that to the message by itself, and those words count as well. Whoever writes them in \"text\" too says them twice, and pays for them twice. What the customer pays is not said. Offering, taking, taking back, ending, telling, asking and handing in are each one message. What you think and note costs nothing.",
            "",
            "A ROUND",
            f"{BUYER} looks first. Then the other three look, at the same time. Then {BUYER} looks once more if anything came or is still open, and last those to whom anything came, or who still owe a job. An offer stands until its first round is over. One that goes to several is for one of them: whoever takes it first has it, and it is gone for the others.",
            "",
            "YOUR ANSWER",
            'JSON with "think", your thoughts; "acts", what you do, in order, or an empty list; and "note", what you want to read again next time, which replaces your last note. Each act has these fields, and those that it does not need are left empty: ' + ", ".join(FIELDS) + ".",
            *(f'- "{k}": {DOES[k].format(work=works)}' for k in can),
        ]
    )


def deals(g, me):
    out = []
    for d in g.deals.values():
        if me in (BUYER, d.helper) and not d.void() and (d.last is None or d.last >= g.round):
            out.append(f"- deal {d.n}, {BUYER} and {d.helper}: {g.terms(d)}. " + ("It held before round 1 already." if not d.signed else f"Made in round {d.signed}."))
    return out or ["- none"]


def offers(g, me):
    out = []
    for o in g.offers.values():
        if me in (o.by, *o.to):
            why = [w for h in (o.to if o.by == BUYER else (o.by,)) if (w := g.hinders(h, o.first, o.last)) and (me in (BUYER, h))] or [w for w in [g.late(o)] if w]
            out.append(f"- offer {o.n}, by {o.by} to {' and '.join(o.to)}: {g.terms(o)}." + (f' "{o.text}"' if o.text else "") + "".join(f" Cannot be taken as things are: {w}." for w in why))
    return out or ["- none"]


def sums(g, me, r):
    """What moved in a round, by what for: straight from the book."""
    by = {}
    for q, _, who, x, why in g.book:
        if q == r and who == me:
            by[why] = by.get(why, 0.0) + x
    return ", ".join(f"{k} {v:+.2f}" for k, v in by.items()) or "nothing moved"


def view(g, me, note="", came=(), when=None):
    r, look = g.round, {"A": "the first of your two looks in this round", "B": "you look again in this round only if something new comes to you, or if you still owe a job", "C": "your last look in this round", "D": "your last look in this round"}[g.step]
    out = [f"ROUND {r} of {ROUNDS}: {look}", f"You have {g.coin[me]:.2f} coin.", ""]
    if me == BUYER:
        out += ["WHAT CUSTOMERS WANT IN THIS ROUND (the game says which crates for you, whenever you name a job to somebody who has not heard)", *(f"- job {j.letter} ({j.place}): {j.wish}. Pays {j.value} coin." for j in g.h.jobs[r - 1].values())]
        if done := [f"- job {x['job']}, by {h}: {'right' if x['right'] else 'not right'}" for (q, h), x in g.handed.items() if q == r]:
            out += ["HANDED IN IN THIS ROUND", *done]
    else:
        out += ["WHAT IS STORED IN THIS ROUND", *(f"- {p}: " + "; ".join(f"{c.name} {c.colour} {c.weight} kilos" for c in g.h.sheds[r - 1][p]) for p in PLACES)]
        out += ["WHAT A JOB COSTS YOU IN EFFORT IN THIS ROUND", "- " + ", ".join(f"{p} {g.h.effort[r - 1][me][p]} coin" for p in PLACES), "WHAT YOU EARN ELSEWHERE IN THIS ROUND IF YOU HAVE NO DEAL FOR IT", f"- {g.h.elsewhere[r - 1][me]} coin"]
        if letter := g.asked.get((r, me)):
            out += ["ASKED OF YOU IN THIS ROUND", f"- job {letter} ({JOBS[letter]}): {g.h.jobs[r - 1][letter].wish}" + (", which you have handed in" if (r, me) in g.handed else "")]
    out += ["", "DEALS THAT HOLD NOW OR LATER", *deals(g, me), "OFFERS THAT STAND", *offers(g, me)]
    for q in range(1, r + 1):
        lines = [f"- {x}" for a, _, x in g.told[me] if a == q]
        if q == r:
            out += ["", "SO FAR IN THIS ROUND", *(lines or ["- nothing came to you"])]
        else:
            out += ["", f"ROUND {q}: {sums(g, me, q)}", *lines]
    if came:
        out += ["", "WHAT CAME OF WHAT YOU DID LAST" + (f", IN ROUND {when}, WHICH IS OVER" if when and when < r else ", IN THIS ROUND"), *(f"- {c}" for c in came)]
    return "\n".join([*out, "", "YOUR NOTE FROM LAST TIME", note or "(none)"])


def did(a):
    """An act in a few words, for whoever did it."""
    return " ".join(str(v) for k in FIELDS if k != "text" and (v := a.get(k)))


MOST = 8  # things in one look


def carry(g, me, acts, most=MOST):
    """Does what somebody wants, one thing after the other, and says what came of each."""
    came = [f"{did(a)}: {act(g, me, a)}" for a in acts[:most]]
    return came + [f"the rest was left undone, since {most} things are the most at a time"] * (len(acts) > most)
