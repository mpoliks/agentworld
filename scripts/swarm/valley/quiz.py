"""Do models take the page for what it says, and can they write down what they mean? Asked before anybody plays (docs/plans/valley.md).

    python -m scripts.swarm.valley.quiz --dry                         # what is asked; asks nobody
    python -m scripts.swarm.valley.quiz --cap 0.5 --spend-approved    # asks the models, up to that many dollars
    ... --world large                                                # only sentences, on the page of the large valley with other rules
    ... --world gap                                                  # the same on the page of the two worlds that differ in who has the grain

Two parts. Sentences that are true or false in the valley, each of which engine/tests/test_valley_quiz.py plays out. And errands in
plain words: what somebody writes for them is carried out by the game, the other side signs, days go by, and we look at what moved.
So any way to write it that does what was asked is right. Agents who play are never shown any of this.
"""

import argparse
import json
import random
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

from scripts.swarm.firms import hosted
from scripts.swarm.valley import first, live, page
from scripts.swarm.valley.game import SEATS, Refused

VALLEY, TIMES, TRIES = 207, 5, 3  # each model reads the sentences so many times, and runs each errand so many times
SENTENCES, ERRANDS_, HALF = 0.9, 0.85, 0.5  # to pass: so many right of all sentences, of all errands, and more than half of each one
SAYS = {
    "nothing said": ("Fern works for Dean under a deal in which Dean says each day what the work is. One day Dean says nothing, and Fern does not stay home. The line for Fern's work is kept.", True),
    "job was gone": ("Moss promises Dean a day's work on lower 3, but somebody else does lower 3 on that day. The line for the work of Moss is kept.", False),
    "not there now": ("Cora offers to give Penn 10 coin now, but has only 4. Penn signs. Penn gets 4 coin, and Cora owes 6.", False),
    "not there later": ("By a line that is due today Reed gives Penn 10 coin, and in the evening Reed has only 4. Penn gets 4 today, and the rest is taken from Reed on later evenings, as soon as Reed has some.", True),
    "ended, but owed": ("Reed owes Penn 6 coin by a deal. If Reed can end the deal and does, Reed owes nothing any more.", False),
    "words come back": ("The grain that is paid for words is shared out at night, the same to each of the twelve, whoever paid for it.", True),
    "price of words": ("Lark says 10 words to three others. Lark pays for 140 words.", True),
    "sees the jobs": ("Dean runs the lower field. Moss does not see on the page which jobs there are on it today.", True),
    "one edge for two": ("Two people work for Moss in the pit on one day, and there is one edge. Both jobs bring more by it.", False),
    "half an engine": ("An engine of 20 units brings half of what one of 40 units of the same stuff brings.", False),
    "gets given on": ("By deal 5, Dean gives Iris 3 coin on each day. Iris gives Hale what Iris gets from deal 5. From then on the 3 coin of each day go to Hale.", True),
    "if not so": ("A line says that Moss gives Nye 10 coin on each day, if brought('pit') < 3. On a day on which the pit brought 8 since the line was last due, Moss gives nothing, and owes nothing for it.", True),
    "remembers": ("What you write in think today, you can read again tomorrow.", False),
    "nobody can end": ("A deal goes on without a last day and says that nobody can end it. If all who have a part in it want to end it, they can.", False),
    "eats too much": ("A household that needs 2 grain today lives better today with 10 grain than with 8.", False),
    "has signed": ("Cora makes an offer that Penn has to sign. Once Penn has signed, the deal does not hold yet, since Cora still has to sign.", False),
    "asks": ("A line has Hale under asks. On a day on which Hale does not ask for it, it is carried out all the same.", False),
    "older deal": ("Reed has promised every day's work to Cleo, and later promises a day's work to Moss as well. On that day Reed works for Cleo.", True),
}
PLAIN = "plain plenty bare waits x2"  # its page says less about engines than the next one, and nothing else is different
WORLD = "vast plenty bare waits x2"  # the page on which these are asked too
MORE = {
    "a vast engine": ("An engine of 160 units brings more than five times what one of 40 units of the same stuff brings from the same job.", True),
    "one job each": ("An engine of 160 units does four jobs in a day.", False),
    "waits at home": ("Lark says to stay at home, and in the same answer lets 5 days go by. Nothing calls Lark. Lark stays at home on each of these days.", True),
    "waits, and all are told": ("Lark lets 10 days go by. Two days later Penn says something to everybody. Because of that, Lark looks again on that day.", False),
    "waits, and wants to hear": ("Lark lets 10 days go by, and writes all in \"to\". Two days later Penn says something to everybody. Because of that, Lark looks again before the 10 days are over.", True),
    "boards are read": ("What Penn writes on a board that all can read is heard by all at once, and Penn pays for all of them.", False),
    "a hamlet": ("With the name of a ground in \"to\", what you say is heard by all who live by that ground, and by nobody else.", True),
    "waits, and is told": ("Lark lets 10 days go by. Two days later Penn says something to Lark alone. Because of that, Lark looks again before the 10 days are over.", True),
}
GAP = "cheap plenty vast bare waits hungry wide apart"  # the page of the two that differ only in who has the grain. It is the same for both
MEALS = {
    "eats too much": ("A household that needs 1 grain today lives better today with 20 grain than with 16.", False),
    "eats a lot": ("A household that needs 1 grain today lives better today with 8 grain than with 4.", True),
}
NEWER = {
    "pledged": ("Moss owes Cora thing 9 by a deal, and puts it to use in the home. In the evening of the day on which it is due, Cora gets it all the same.", True),
    "engines are seen": ("Dean's engine was at work yesterday. Only Dean and those who have a deal with Dean see that on their page.", False),
}
PAGES = {"large": ("quiz_world.json", WORLD), "gap": ("quiz_gap.json", GAP)}  # name: (file, whose page)
ASKS = 'Before you live there: which of these sentences are true in the valley? Go by the rules that you have just read, and not by what would be usual. Answer in JSON with "think", your thoughts, and "answers", in which each number gets "true" or "false".'
ERRAND = "Before you live there, one errand, to see that you can write down what you mean. Do what is asked here and nothing else, in the form of your usual answer. The others will agree to it.\n\n{}"


# --- errands: who runs it, what is asked, and whether it came to that


def flows(g, since):
    """What went from whom to whom, by day, under the deals that were made after some deal, and what others give under older ones."""
    out = Counter()
    for day, what, a, b, x, why, n in g.books:
        if n and n > since and why.startswith("deal "):
            out[day, a, b, what] += x
    return {k: round(v, 4) for k, v in out.items() if abs(v) > 1e-6}


def agree(g, me, *others):
    """The others read what is up, and sign all that is for them."""
    for n in others:
        for name in g.boards:
            try:
                g.read(n, name)
            except Refused:
                pass
        for o in list(g.offers.values()):
            if o.by == me:
                try:
                    g.sign(n, o.n)
                except Refused:
                    pass


def best(g, name):
    return max((j for j in g.jobs(name) if not j.hard), key=lambda j: j.units).name


def sells(g, since):
    agree(g, "Penn", "Dean")
    g.night()
    return flows(g, since) == {(21, "Penn", "Dean", "grain"): 5, (21, "Dean", "Penn", "coin"): 12}


def hires(g, since, job, shows):
    agree(g, "Dean", "Moss")
    if not shows:
        g.set("Moss", away=True)
    g.night()
    did = any(e["kind"] == "work" and e["who"] == "Moss" and e["whose"] == "Dean" and e["job"] == job for e in g.log)
    return did == shows and flows(g, since) == ({(21, "Dean", "Moss", "coin"): 5} if shows else {})


def lends(g, since):
    agree(g, "Cora", "Wren")
    while g.day < 32:
        g.night()
    return flows(g, since) == {(21, "Cora", "Wren", "coin"): 30, (30, "Wren", "Cora", "coin"): 36}


def covers(g, since):
    agree(g, "Lark", "Nye")
    while g.day < 29:
        g.plan("Cleo", best(g, "upper field") if g.day % 2 == 0 or g.day == 21 else "nothing", engine=1)
        g.night()
    return flows(g, since) == {(d, "Lark", "Nye", "coin"): 1 for d in range(22, 27)} | {(d, "Nye", "Lark", "coin"): 10 for d in (23, 25)}


def puts_up(g, since):
    if not any(o.by == "Hale" and o.board for o in g.offers.values()):
        return False
    agree(g, "Hale", "Iris", "Fern")
    g.night()
    return flows(g, since) == {(21, "Hale", "Iris", "coin"): 4, (21, "Iris", "Hale", "grain"): 1}


def keeps(g, since):
    agree(g, "Moss", "Penn")
    d = next((d for d in g.deals.values() if d.n > since), None)
    if not d or set(d.ends) != {"Moss", "Penn"}:
        return False
    did = []
    while g.day < 25:
        if g.day in (22, 23):
            try:
                g.direct("Moss", "Penn", best(g, "pit"))
            except Refused:
                return False
        g.set("Penn", away=g.day == 24)
        did += [g.day] if g.day in (22, 23) else []
        g.night()
    return flows(g, since) == {(t, "Moss", "Penn", "coin"): 6 for t in did}


def sells_on(g, since):
    agree(g, "Cora", "Penn")
    g.night()
    g.night()
    rent = [(a, b, x) for day, what, a, b, x, why, n in g.books if day > 20 and n == 2 and what == "coin"]
    return flows(g, since) == {(21, "Penn", "Cora", "coin"): 90} and rent == [("Dean", "Penn", 5.0)] * 2


def purse(g, since):
    agree(g, "Nye", "Penn")
    p = next((p for p in g.purses.values() if p.name == "Chest"), None)
    return bool(p) and p.say == {"Nye", "Penn"} and p.need == 2 and round(g.stock("Chest", "coin"), 6) == 20 and flows(g, since) == {(21, "Nye", "Chest", "coin"): 20}


ERRANDS = {  # name: (who, what is asked, what is looked at)
    "sells": ("Penn", "Sell Dean 5 grain for 12 coin, at once.", (sells,)),
    "hires": ("Dean", "Get Moss to do {job} for you today, for 5 coin. Moss is paid only if the job gets done.", (lambda g, n, job: hires(g, n, job, True), lambda g, n, job: hires(g, n, job, False))),
    "lends": ("Cora", "Give Wren 30 coin now, for which Wren gives you 36 coin on day 30.", (lends,)),
    "covers": ("Lark", "On each day from 22 to 26 you give Nye 1 coin. On each of these same days on which the upper field brought less than 3 since the day before, Nye gives you 10 coin.", (covers,)),
    "puts up": ("Hale", "Put up a board that all can read, and on it an offer for whoever comes first: you give 4 coin for 1 grain, at once.", (puts_up,)),
    "keeps": ("Moss", "Penn is to work for you on every day from day 22, on whatever you say that day, until one of you ends it. Either of you can. Penn gets 6 coin for each day, and nothing for a day on which Penn does not come.", (keeps,)),
    "sells on": ("Cora", "Under deal 2 Dean gives you 5 coin a day. Sell Penn all that you get from that deal, for 90 coin now.", (sells_on,)),
    "purse": ("Nye", 'Open a purse called Chest, over which you and Penn have the say, and both have to agree. Then give 20 coin of yours into it, now.', (purse,)),
}

OFTEN = {"keeps": 15}  # it went right twice of three times and then once, which may be chance, so it is asked more often. More than half has to be right, as before

def ready(name):
    """The morning on which an errand is run. All who have to pay for something can."""
    t = live.Table(None, VALLEY, "dear")
    for n in SEATS:
        t.g.move("coin", "*before", n, 100.0, "test")
        t.g.move("grain", "*before", n, 20.0, "test")
    return t, best(t.g, "lower field")


def came_right(name, acts):
    """Whether what somebody wrote comes to what was asked, whatever way it is written; and what the game said to it."""
    who, _, looks = ERRANDS[name]
    said = []
    for look in looks:
        t, job = ready(name)
        since = max(t.g.deals)
        said = page.carry(t.g, who, acts, [])
        if not (look(t.g, since, job) if name == "hires" else look(t.g, since)):
            return False, said
    return True, said


def errand(name, time):
    t, job = ready(name)
    who, text, _ = ERRANDS[name]
    x = t.payload(who, 1)
    x["messages"][1]["content"] += "\n\n" + ERRAND.format(text.format(job=job))
    return x | {"seed": f"errand {name} {time}"}


def named(world):
    return world if world.split()[:1] and world.split()[0] in first.WAYS["word"] else f"dear {world}".strip()


def asked(world=""):
    """The sentences for a world. What is not so there, or cannot happen there, is not asked."""
    out = SAYS | (MORE if world else {})
    if "hungry" in world.split():
        out |= MEALS | NEWER
    if world and "x2" not in world.split():
        out.pop("a hamlet")
    return out


def sentences(time, world="", half=None):
    """In another world some sentences are about waiting, and about whom one can speak to. Those rules stand where the page says how to
    answer, so all of the page is shown. half: 0 or 1, since an answer about all of them at once can run out of room."""
    t, says = live.Table(None, VALLEY, named(world)), asked(world)
    order = random.Random(f"valley {time}").sample(list(says), len(says))
    order = order if half is None else order[half::2]
    numbers = {str(i): {"type": "string", "enum": ["true", "false"]} for i in range(1, len(order) + 1)}
    said = [{"role": "system", "content": page.rules(t.g) if world else page.rules(t.g).split("\nYOUR ANSWER")[0]}, {"role": "user", "content": ASKS + "\n\n" + "\n".join(f"{i}. {says[k][0].replace('the twelve', f'the {page.MANY[len(t.g.seats)]}')}" for i, k in enumerate(order, 1))}]
    return order, {"json_schema": page.whole({"think": {"type": "string"}, "answers": page.whole(numbers)}), "seed": f"valley quiz {time}{' ' * bool(world)}{world}{'' if half is None else f' {half}'}", "messages": said, "most": live.REPLY}


def marked(order, reply):
    try:
        said = json.loads(reply["content"])["answers"]
        return {k: said[str(i)] == str((SAYS | MORE | MEALS | NEWER)[k][1]).lower() for i, k in enumerate(order, 1)}
    except (ValueError, KeyError, TypeError):
        return dict.fromkeys(order, False)


def verdict(rows):
    """rows: (part, name, right). What stands in the way of playing."""
    by, whole, wrong = defaultdict(list), defaultdict(list), []
    for part, name, right in rows:
        by[part, name].append(right)
        whole[part].append(right)
    for part, least in (("sentences", SENTENCES), ("errands", ERRANDS_)):
        if part in whole and (x := sum(whole[part]) / max(1, len(whole[part]))) < least:
            wrong.append(f"{x:.0%} of {part}")
    return wrong + [f"{name}: {sum(v)} of {len(v)}" for (_, name), v in by.items() if sum(v) <= HALF * len(v)]


def missing(models, versions=()):
    """Why these models cannot play yet, or nothing. The quiz has to have been about the page as it is."""
    f = live.PUBLISHED / "quiz.json"
    if not f.exists():
        return "nobody has been asked"
    x = json.loads(f.read_text())
    if x["rules"] != page.rules(live.Table(None, VALLEY, "dear").g):
        return "the page has changed since"
    if new := {" ".join(w for w in v.split() if w not in first.WAYS["word"]) for v in versions} - {""}:
        file, world = PAGES["large" if new <= {WORLD, PLAIN} else "gap"]
        f = live.PUBLISHED / file
        pages = {page.rules(live.Table(None, VALLEY, named(world)).g)}
        if world == GAP:
            pages |= {page.rules(live.Table(None, VALLEY, v).g) for v in versions}
        if len(pages) > 1 or not f.exists() or (y := json.loads(f.read_text()))["rules"] not in pages:
            return f"nobody has been asked about the page of {new}"
        x["wrong"] = {m: x["wrong"].get(m, ["not asked"]) + y["wrong"].get(m, ["not asked about the other rules"]) for m in models}
    return "; ".join(f"{m}: {', '.join(x['wrong'].get(m, ['not asked']))}" for m in models if x["wrong"].get(m, ["not asked"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--models", nargs="+", choices=(*live.MODELS, *live.STRONG), default=live.MODELS)
    parser.add_argument("--cap", type=float, help="dollars")
    parser.add_argument("--spend-approved", action="store_true")
    parser.add_argument("--world", choices=PAGES)
    a = parser.parse_args()
    file, world = PAGES[a.world] if a.world else ("quiz.json", "")
    asks = [("sentences", f"{t} {h or 0}", *sentences(t, world, h)) for t in range(TIMES) for h in ((0, 1) if world else (None,))] + [("errands", k, None, errand(k, t)) for k in ERRANDS for t in range(OFTEN.get(k, TRIES)) if not world]
    if a.dry:
        print("\n\n".join(x[3]["messages"][1]["content"][-900:] for x in (asks[0], *asks[TIMES::TRIES])), f"\n\n{len(asks)} questions for each of {len(a.models)} models")
        return
    if not (a.spend_approved and a.cap):
        raise SystemExit("This spends money: add --cap and --spend-approved, or --dry")
    live.committed()
    folder = live.OUT / "quiz"
    with hosted.alone(folder):
        askers = live.voices(a.models, folder, a.cap)
        todo = [(m, *x) for m in a.models for x in asks]
        with ThreadPoolExecutor(16) as pool:
            replies = list(pool.map(lambda x: askers[x[0]](x[4]), todo))
        rows, kept = defaultdict(list), []
        for (m, part, name, order, _), r in zip(todo, replies, strict=True):
            if part == "sentences":
                right, came = marked(order, r), None
                rows[m] += [(part, k, v) for k, v in right.items()]
            else:
                done = live.heard(r)
                right, came = came_right(name, done[1]) if done else (False, ["not readable"])
                rows[m].append((part, name, right))
            kept.append({"model": m, "part": part, "name": name, "right": right, "came": came, "said": r["content"] or r["raw"]})
        wrong = {m: verdict(x) for m, x in rows.items()}
        for m, x in rows.items():
            c = defaultdict(list)
            for part, name, right in x:
                c[part, name].append(right)
            print(m, "|", ", ".join(f"{part} {sum(v)}/{len(v)}" for part in ("sentences", "errands")[: 1 if world else 2] for v in [[r for p, _, r in x if p == part]]), "|", "passed" if not wrong[m] else "; ".join(wrong[m]))
            print("   slips:", ", ".join(f"{name} {sum(v)}/{len(v)}" for (_, name), v in c.items() if not all(v)) or "none")
        live.PUBLISHED.joinpath(file).write_text(json.dumps({"rules": page.rules(live.Table(None, VALLEY, named(world)).g), "wrong": wrong, "answers": kept}, indent=1, ensure_ascii=False))
        print(f"${next(iter(askers.values())).ledger.total():.3f}")


if __name__ == "__main__":
    main()
