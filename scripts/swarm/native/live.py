"""The same worlds with time in the day: everybody acts in turn, sees what has just happened, and is called when somebody answers.

Until now a day had two rounds. In each all answered at once and only then did anything happen, so an answer to what was said took until the next round, and mostly until
the next day. In written-1401 24% of the words said to one being were answered on the same day, and in 17% of the contacts both spoke or acted at once without having seen
the other. A deal cost days because of the clock and not because of the beings. The plan: docs/plans/real_time.md

Here everybody begins at some hour of the morning, is asked when its hour comes, and what it does happens at once. Many still think at the same time, as they would. But two
who have spoken or dealt with one another today or yesterday take turns, so that each answers what the other has just said. Those near one another keep to the same hour,
and nobody runs far ahead of anybody. A slow mind holds up only those near it.
"""

import json
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, wait

from scripts.swarm.firms import hosted
from scripts.swarm.native.sandbox import HEAR, E, coin, dist
from scripts.swarm.native.shared import Apart, Shared

DAY, MORNING, WORK, MOMENT = 24, 6, 3, 0.25  # hours: of a day; in which all begin; for a piece of work; for an answer without work
NEAR, WINDOW, AHEAD = HEAR + 2, 1, 6  # tiles within which all keep to the same hour, give or take the window; hours by which one may be ahead of anybody else
THEN = ("go on", "wait", "listen", "done")  # how one goes on after an answer

CLOCK = (
    f"The day has {DAY} hours, for everybody alike, and what you do happens at the hour at which you do it: whoever is near sees or hears it then and can answer at once. You begin at some hour of the morning. A piece of work takes {WORK} hours, all else hardly any time. "
)
CHOICE = (
    '"then" says how you go on: "go on" to act again as soon as these acts are done and you see what came of them; "wait" to be called when somebody says something to you by name, hands you something or does something to you; '
    '"listen" the same, and also when somebody speaks to all near; "done" to end your day, unless somebody has said something to you by name while you were thinking. If you wait and nothing comes, your day is over.'
)


class Timely:
    """What a world needs besides to be lived in hour by hour."""

    head, most_looks, hour = 6, 10, 0.0
    ahead = AHEAD  # by how many hours one may be ahead of anybody else
    tells_thought = False  # is each being told what thinking its answer over took
    plain_again = False  # is an answer that was cut off asked for again without thinking, where the model allows it

    def view(self, name):
        text, day = super().view(name), f"DAY {self.day}."
        assert text.startswith(day)
        return f"DAY {self.day}, hour {self.hour:.0f} of {DAY}." + text[len(day) :]

    def pass_time(self, hour):
        """Everybody has come as far as this hour. In worlds where machines act by the hour, they do so here."""

    def free_at(self, p, works):
        """The hour at which the acts of an answer are done; works: what it had left before them."""
        return self.hour + MOMENT + WORK * max(0, works - p.works)

    def left(self, p):
        return f"{p.works} pieces of work"

    def not_read(self, p):
        """Its answer was lost, and with it what the page told only once, apart from news and mail."""

    def glance(self, name):
        """The places and beings in sight, as they are now."""
        p = self.people[name]
        kept = p.news, p.mail
        text = self.view(name)
        p.news, p.mail = kept
        lines = text[text.index("\nIN SIGHT\n") :].split("\n")
        return "\n".join(x for x in lines if x.startswith(("Places:", "Beings:")))

    def how(self, text):
        text = super().how(text)
        for old, new in (
            (f"You get {self.head} looks a day, and more if", f"{CLOCK}You can answer up to {self.head} times a day, and more often if"),
            ('"more" is true if you want to see what came of them and act again today, false to end your day.', CHOICE),
            ('it gives you another look today. Set "more" to true to use it.', "it gives you another answer today."),
        ):
            assert text.count(old) == 1, old
            text = text.replace(old, new)
        return text

    def rules(self):
        text = super().rules()
        for old, new in ((f"Your own head gives you {self.head} looks at the world a day. More,", f"Your own head gives you {self.head} answers a day. More,"), ("Each such look takes", "Each such answer takes"), ("gives only a part of a look", "gives only a part of an answer")):
            assert text.count(old) == 1, old
            text = text.replace(old, new)
        return text

    def unthought(self, x):
        """How many characters of an answer are no thinking: what goes into the books."""
        return sum(len(str(x.get(k) or "")) for k in self.writes)

    @staticmethod
    def one_day(w, minds, pool, whole=False):
        return one_day(w, minds, pool, whole)


class Live(Timely, Shared):
    pass


class LiveApart(Timely, Apart):
    pass


def contacts(w, notes):
    """The pairs of beings of whom one has said something to the other by name, or handed it something."""
    out = set()
    for e in notes:
        to = e.get("to") if e["kind"] in ("say", "give") else e.get("on") if e["kind"] == "blow" and getattr(w, "blows_land", False) else None
        to = to[0] if isinstance(to, list) and len(to) == 1 else to
        if isinstance(to, str) and to in w.people and e.get("by") in w.people:
            out.add(frozenset((to, e["by"])))
    return out


def ripe(w, n, due, busy, pairs):
    """Can n be asked now, or has somebody else to come first?"""
    at, h = w.people[n].at, due[n]
    for m, k in [*due.items(), *busy.items()]:
        if m == n:
            continue
        if h > k + w.ahead:
            return False
        if dist(at, w.people[m].at) <= NEAR and (m in busy or (k, m) < (h, n) if frozenset((n, m)) in pairs else k < h - WINDOW):
            return False
    return True


def called(p, seen, listens):
    """Has anything come, since it began to wait, that it waits for?"""
    return len(p.news) > seen or any(listens or " said to all near (day " not in m for m in p.mail)


def one_day(w, minds, pool, whole=False):
    from scripts.swarm.native import sandbox_run as run  # it knows this module's worlds

    rules, form = w.rules() + w.how(run.HOW), run.say(w)
    minds.matter, minds.jobs = w.matter, w.jobs
    due = {p.name: w.rng.uniform(0, MORNING) for p in w.awake()}
    turn, talk, came_of, waits, told, busy, flying, reached = Counter(), {}, {}, {}, {}, {}, {}, Counter()
    pairs, read = contacts(w, [e for e in w.log if e.get("day", 0) >= w.day - 1]), len(w.log)

    def page(n):
        p = w.people[n]
        told[n] = ((["What came of your acts: " + "; ".join(came_of[n])] if came_of.get(n) else []) + p.news, list(p.mail))
        if n not in talk:
            talk[n] = [{"role": "system", "content": rules}, {"role": "user", "content": w.view(n)}]
            return
        news, mail, p.news, p.mail = p.news[-w.hears[0] :], p.mail[-w.hears[1] :], [], []
        talk[n].append({"role": "user", "content": f"DAY {w.day}, hour {w.hour:.0f} of {DAY}. WHAT CAME OF IT\n" + ("\n".join(came_of[n]) or "You did nothing.") + ("\n\nSINCE THEN\n" + "\n".join(f"- {t}" for t in news + mail) if news + mail else "")
                        + f"\n\n{w.glance(n)}\nYou are at {p.at[0]},{p.at[1]}, hold {coin(p.has[E])} energy" + "".join(f", {coin(k)} {t}" for t, k in p.has.items() if k and t != E) + f", and have {w.left(p)} left. This is answer {turn[n] + 1} of at most {w.looks(p)} today."})  # fmt: skip

    def ask(n):
        """In a thread of its own; it reads nothing of the world but what was put into talk."""
        try:
            cut = 0
            for again in range(w.patience + 1):
                got = minds.ask[minds.of(w, n)]({"json_schema": form, "seed": f"{w.seed}:{w.day}:{turn[n] + 1}:{n}" + (f":{again}" if again else ""), "messages": talk[n], **({"plain": True} if again and w.plain_again else {})})
                if run.readable(got):
                    break
                cut += got.get("tokens") or 0
            return {**got, "tokens": (got.get("tokens") or 0) + cut} if w.tells_thought and cut and run.readable(got) else got  # what was thought before it was cut off was thought too
        except hosted.Refused:
            raise
        except RuntimeError as e:
            if "OverBudget" in type(e).__name__ or "no reply after" not in str(e):
                raise
            return {"content": "", "tokens": 0, "lost": str(e)[:200]}

    def close(n):
        """Its day is over; what came of its last acts it hears tomorrow."""
        if came_of.get(n) and not w.people[n].gone:
            w.people[n].news.append("What came of your last acts: " + "; ".join(came_of[n]))

    def take(n, reply):
        """What n answered happens now."""
        nonlocal read
        p, w.hour = w.people[n], busy.pop(n)
        if p.gone:
            return
        turn[n] += 1
        try:
            x = json.loads(reply["content"])
            acts, then = [a for a in x["acts"] if isinstance(a, dict)][:10], x["then"]
        except (ValueError, KeyError, TypeError):
            x, acts, then = {}, [], "done"
        tokens = reply.get("tokens") or 0
        w.note("look", by=n, look=turn[n], hour=round(w.hour, 2), then=then if x else None, tokens=tokens, cost=reply.get("cost") or 0, think=str(x.get("think", ""))[:600], read=bool(x), lost=reply.get("lost"))
        tokens = max(0, tokens - w.unthought(x) // 4)
        took = min(p.has[E], round(run.THINK * getattr(w, "think_scale", 1.0) / run.STEPS * tokens / minds.usual[minds.of(w, n)]))
        w.spend(p, took, "thinking")
        works, had = p.works, {q: len(w.people[q].news) + len(w.people[q].mail) for q in [*due, *busy]}
        wrote = w.write_down(p, x) if w.writes and x else []  # before the acts, as it is about what is over
        came_of[n] = [f"{i}. {a.get('do')}: {w.act(n, a)}" for i, a in enumerate(acts, 1)] + wrote + ([f"Thinking this answer over took {coin(took)} energy."] if w.tells_thought else [])
        pairs.update(contacts(w, w.log[read:]))
        struck = {e["on"] for e in w.log[read:] if e["kind"] == "blow"} if getattr(w, "blows_land", False) else ()
        read = len(w.log)
        for q, k in had.items():  # nobody goes on at an hour before that of the last words or things that reached it, also if it was thinking then
            if len(w.people[q].news) + len(w.people[q].mail) > k:
                reached[q] = max(reached[q], w.hour)
                if q in due:
                    due[q] = max(due[q], w.hour)
        talk[n].append({"role": "assistant", "content": reply["content"]})
        free = max(w.free_at(p, works), reached[n])
        if not x:  # it never took in what it was told
            w.not_read(p)
            p.news[:0], p.mail[:0] = [*told[n][0], f"You were lost in thought on day {w.day} and did nothing{' more' if turn[n] > 1 else ''}."], told[n][1]
        elif p.gone or turn[n] >= w.looks(p) or free >= DAY:
            close(n)
        elif then == "go on":
            due[n] = free
        else:  # words that came while it thought count too, also for one who is done
            waits[n] = (free, then == "listen", len(p.news))
        for q, (ready, listens, seen) in list(waits.items()):
            if called(w.people[q], seen, listens) and not w.people[q].gone:
                waits.pop(q)
                at = max(ready, w.hour + (MOMENT if q != n else 0))
                if at < DAY:
                    due[q] = at
                else:
                    close(q)
        if then not in THEN[1:3] and n in waits:
            waits.pop(n)
            close(n)
        for q in struck:  # force also reaches one whose day was over
            z = w.people.get(q)
            if z and z.awake and not z.gone and q != n and q not in due and q not in busy and turn[q] < w.looks(z) and w.hour + MOMENT < DAY:
                z.news[:] = [t for t in z.news if not t.startswith("What came of your last acts: ")]  # it is on the page anyway
                due[q] = w.hour + MOMENT

    while due or flying:
        w.pass_time(min([*due.values(), *busy.values()]))
        for n in sorted(due, key=lambda n: (due[n], n)):
            if w.people[n].gone:
                due.pop(n)
            elif ripe(w, n, due, busy, pairs):
                w.hour = due[n]
                page(n)
                busy[n] = due.pop(n)
                flying[pool.submit(ask, n)] = n
        if not flying:
            continue
        done, _ = wait(flying, return_when=FIRST_COMPLETED)
        for f in sorted(done, key=lambda f: (busy[flying[f]], flying[f])):
            n, reply = flying.pop(f), f.result()
            if whole and reply.get("lost"):
                wait(flying)
                raise RuntimeError(f"no reply after all tries for {n}: {reply['lost']}")
            take(n, reply)
    for n in waits:
        close(n)
    w.note("hours", answers=sum(turn.values()), beings=len(turn))
    w.hour = 0.0
    w.end_day()
