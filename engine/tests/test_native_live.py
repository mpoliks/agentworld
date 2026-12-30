"""Time in the day: who has spoken is answered on the same day, and nobody hears a word before it was said."""

import itertools
import json
import pickle
import random
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from scripts.swarm.native import sandbox_run
from scripts.swarm.native.live import AHEAD, HEAR, Live, LiveApart, contacts
from scripts.swarm.native.sandbox import E
from scripts.swarm.native.shared import Shared


def act(do, to="", what="", units=0, text=""):
    return {"do": do, "to": to, "what": what, "units": units, "text": text}


class Minds:
    """Answers made up by one function of who is asked and what the page says that it has not seen before."""

    def __init__(self, answer):
        self.answer, self.usual, self.ask, self.asked = answer, {"m": 1000}, {"m": self.reply}, []

    def of(self, w, n):
        return "m"

    def reply(self, x):
        n, page = x["seed"].split(":")[3], x["messages"][-1]["content"]
        self.asked.append((n, page))
        acts, then = self.answer(n, page)
        return {"content": json.dumps({"think": "", "private": "", "public": "", "acts": acts, "then": then, "more": then != "done"}), "tokens": 100, "cost": 0}


def world(kind, near=True, seed=5):
    w = kind(seed, people=30)
    a, b, *rest = w.awake()
    end = w.size - 1
    a.at = (2, 2)
    b.at = (2, 2) if near else (end, end)
    for q in rest:  # out of the way of the two
        q.at = (end, 0)
    w.bring(b, "stone", 600)
    return w, a, b


def days(w, minds, most=6):
    loop = getattr(w, "one_day", sandbox_run.one_day)
    with ThreadPoolExecutor(16) as pool:
        for _ in range(most):
            loop(w, minds, pool, whole=True)
            if any("PAID" in str(e.get("text", "")) for e in w.log):
                return w.day - 1
    return None


def work_for_pay(a, b):
    """An offer, a yes, a part paid before, the work done and told, and the rest paid: each waits for the one before."""

    def answer(n, page):
        fresh = page.split("SINCE YOU LAST LOOKED")[-1] if "SINCE YOU LAST LOOKED" in page else re.split("SINCE THEN|MEANWHILE", page)[-1] if re.search("SINCE THEN|MEANWHILE", page) else ""
        if n == a.name:
            if "I WILL" in fresh:
                return [act("give", b.name, E, 1, "HALF")], "wait"
            if "IT STANDS" in fresh:
                return [act("give", b.name, E, 1, "PAID")], "done"
            return ([act("say", b.name, text="WILL YOU BUILD?")] if page.startswith("DAY 1") and "MY OFFER" not in page and not any(m[0] == n for m in seen) else []), "wait"
        if n == b.name:
            if "WILL YOU BUILD?" in fresh:
                return [act("say", a.name, text="I WILL")], "wait"
            if "HALF" in fresh:
                return [act("build", "new", "3 stone", text="a pump"), act("say", a.name, text="IT STANDS")], "wait"
            return [], "wait"
        return [], "done"

    seen = []

    def once(n, page):
        out = answer(n, page)
        seen.append((n, page))
        return out

    return once


def test_a_deal_of_five_steps_takes_one_day_and_took_three_or_more():
    took = {}
    for kind in (Live, Shared):
        w, a, b = world(kind)
        w.engineer = lambda text, body: ({}, "nothing")
        took[kind] = days(w, Minds(work_for_pay(a, b)))
        assert len([z for z in w.programs.values() if z.by == b.name]) == 1
    assert took[Live] == 1 and took[Shared] >= 3


@pytest.mark.parametrize("kind", [Live, LiveApart])
def test_words_are_heard_after_they_are_said_and_two_who_talk_take_turns(kind):
    w = kind(7, people=20)
    names = list(w.people)

    def answer(n, page):
        r = random.Random(n + page)
        near = [m for m in names if f"{m} at " in page.split("Beings:")[-1]]
        time.sleep(r.random() * 0.004)
        acts = [act("say", r.choice(near), text=f"<{r.random()}>")] if near else [act("move", f"{r.randint(8, 20)} {r.randint(8, 20)}")]
        return [*acts, act("gather", units=1)], r.choice(["go on", "wait", "wait", "listen", "done"])

    minds = Minds(answer)
    days(w, minds, most=4)
    said, hour = {}, {}
    for e in w.log:
        if e["kind"] == "look":
            hour[e["by"]] = e["day"] * 24 + e["hour"]
        elif e["kind"] == "say":
            said[e["text"]] = hour[e["by"]]
    heard = 0
    for _, page in minds.asked:
        day, at = map(int, re.match(r"DAY (\d+), hour (\d+)", page).groups())
        for word in re.findall(r"<[\d.e-]+>", page):
            heard += 1
            assert said[word] <= day * 24 + at + 0.51  # the page rounds the hour
    assert heard > 40
    # two who talk: whoever answers has read all that the other said to it before that hour
    looks = [e for e in w.log if e["kind"] == "look"]
    assert max(b["hour"] for b in looks) < 24
    assert all(b["hour"] >= a["hour"] - AHEAD - 0.01 for a, b in itertools.pairwise(looks) if a["day"] == b["day"])
    pickle.loads(pickle.dumps(w)).audit()


def test_two_who_talk_are_never_asked_at_the_same_time():
    w, a, b = world(Live)
    inside, both, lock = set(), [], threading.Lock()

    def answer(n, page):
        if n not in (a.name, b.name):
            return [], "done"
        with lock:
            inside.add(n)
            both.append(len(inside))
        time.sleep(0.01)
        with lock:
            inside.discard(n)
        return [act("say", b.name if n == a.name else a.name, text="and you?")], "go on"

    w.note("say", by=a.name, to=[b.name], text="before")
    assert contacts(w, w.log) == {frozenset((a.name, b.name))}
    days(w, Minds(answer), most=2)
    assert max(both) == 1 and len(both) == 24


def test_a_slow_one_far_away_holds_nobody_up():
    w, a, b = world(Live, near=False)
    assert max(abs(a.at[0] - b.at[0]), abs(a.at[1] - b.at[1])) > HEAR + 2
    order = []

    def answer(n, page):
        if n == b.name:
            time.sleep(0.3)
        order.append(n)
        return [], "go on" if n == a.name else "done"

    days(w, Minds(answer), most=1)
    assert order.count(a.name) == w.head and order.index(b.name) > 6


def test_who_was_cut_off_hears_it_again_and_who_is_done_hears_what_was_said_meanwhile():
    w, a, b = world(Live)
    minds = Minds(lambda n, page: ([act("say", b.name, text="ARE YOU THERE")], "done") if n == a.name else ([], "wait"))
    plain = minds.reply
    minds.ask = {"m": lambda x: {"content": "{cut", "tokens": 100, "cost": 0} if f":{b.name}" in x["seed"] and "ARE YOU" in x["messages"][-1]["content"] and x["seed"].split(":")[1] == "1" else plain(x)}
    with ThreadPoolExecutor(8) as pool:
        w.one_day(w, minds, pool)
        assert any("ARE YOU THERE" in m for m in b.mail) and any("lost in thought" in m for m in b.news)
        w.one_day(w, minds, pool)
    assert any(n == b.name and page.startswith("DAY 2") and "ARE YOU THERE" in page for n, page in minds.asked)


def test_the_old_worlds_keep_their_two_rounds():
    assert not hasattr(Shared(5, people=4), "one_day")
    assert "more" in sandbox_run.say(Shared(5, people=4))["properties"] and "then" in sandbox_run.say(Live(5, people=4))["properties"]
    text = Live(5, people=4).how(sandbox_run.HOW)
    assert '"more"' not in text and "looks a day" not in text
