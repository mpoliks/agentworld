"""Attempts at anything in the self-governed economy, with scripted agents and a scripted nature."""

import json
import pickle
import random

import pytest

from engine.tests.test_firms_commons import act, lawmaking, next_day
from scripts.swarm.firms import commons_run as run
from scripts.swarm.firms import lasting_run as lr
from scripts.swarm.firms import state_run as sr
from scripts.swarm.firms.commons import Commons
from scripts.swarm.firms.ventures import Ventures


def says(n=1, **more):
    return {"attempt": n, "possible": True, "answer": "It needs work.", "needs": 60, "nights": 2, "chance": 95, "if_it_works": "There is a thing.",
            "changes": [{"what": "customers", "who": "Dune", "percent": 50, "days": 3}, {"what": "goods_cost", "who": "Dune", "percent": -20, "days": 0}], **more}  # fmt: skip


def fresh(**more):
    w = Ventures(7, lr.STAFFED)
    w.assembly, w.listed = True, False
    w.nature = lambda w, new: ([says(n, **more) for n in new], 10)
    w.act("Birch boss", {"attempts": [{"title": "Thing", "text": "We make a thing."}]})
    return w


def back(w, person, amount, n=1, source="firm"):
    w.act(person, {"backing": [{"attempt": n, "amount": amount, "from_account": source}]})


def test_an_attempt_is_weighed_backed_by_several_done_and_changes_the_world():
    w = fresh()
    back(w, "Birch boss", 10)
    assert "is not looking for money" in w.view("Birch boss")
    next_day(w)
    assert "needs 60.00, has 0.00; then 2 nights of work, 95% likely" in w.view("Dune 1")
    public, before = w.public, w.cost(w.firms["Dune"], "goods")
    back(w, "Birch boss", 50)
    back(w, "Birch boss", -20)
    back(w, "Dune 1", 500)
    w.audit()
    assert w.funds["fund attempt 1"] == 6000 and w.attempts[1]["given"] == {"Birch": 3000, "Dune": 3000}
    w.attempts[1]["chance"] = 100
    w.weigh(), w.work_on()
    w.audit()
    assert w.public == public + 6000 and "fund attempt 1" not in w.funds and w.attempts[1]["state"] == "under way"
    next_day(w), next_day(w), next_day(w)
    assert w.attempts[1]["state"] == "worked" and w.factor("customers") == 1.5
    assert w.cost(w.firms["Dune"], "goods") == round(before * 0.8) and w.cost(w.firms["Cedar"], "goods") == before
    assert "There is a thing." in w.view("Flint boss") and "+50% for all" in w.file_of_state() and "worked" in w.file_of_nature({})
    for _ in range(4):
        next_day(w)
    assert w.factor("customers") == 1 and w.cost(w.firms["Dune"], "goods") == round(before * 0.8)


def test_what_is_impossible_or_finds_no_money_costs_nothing_and_a_failure_changes_nothing():
    w = fresh(possible=False, answer="Nobody can do that.")
    next_day(w)
    back(w, "Birch boss", 10)
    assert w.attempts[1]["state"] == "impossible" and "Nobody can do that." in w.view("Birch boss") and not w.funds
    w = fresh()
    next_day(w)
    back(w, "Dune 1", 5, source="own")
    back(w, "Birch boss", 7)
    w.carry_out({"acts": []}, 0)
    w.laws[1] = {"title": "x", "text": "x", "by": "x", "since": 1}
    w.carry_out({"acts": [act("pay", to="fund attempt 1", amount=9, **{"from": "public"})]}, 0)
    held = w.funds["fund attempt 1"]
    own = w.attempts[1]["given"].get("Dune 1", 0)
    assert held == 1600 + own
    for _ in range(11):
        next_day(w)
        w.audit()
    assert w.attempts[1]["state"] == "never funded" and "fund attempt 1" not in w.funds
    w = fresh()
    next_day(w)
    back(w, "Birch boss", 60)
    w.attempts[1]["chance"] = 0
    next_day(w), next_day(w), next_day(w)
    assert w.attempts[1]["state"] == "failed" and not w.changed and "failed. The money is spent." in w.view("Heron boss")


def test_customers_favour_a_shop_and_limits_hold():
    w = fresh()
    shops = [f for f in w.open_firms() if "shop" in f.lines]
    for f in shops:
        f.goods, f.plan["shop"] = 200, 600
    even = w.shared(shops)[1]
    a = shops[0].name
    w.changed = [{"what": "favour", "who": a, "percent": 20, "until": 99, "attempt": 1}]
    assert w.shared(shops)[1][a] > even[a] and w.favour(a) == 200
    w.changed = [{"what": "customers", "who": "all", "percent": 100, "until": 99, "attempt": 1}] * 5
    assert w.factor("customers") == 3 and sum(w.shared(shops)[1].values()) > 2.5 * sum(even.values())
    w.changed = []
    assert w.shared(shops) == Commons.shared(w, shops)  # nothing attempted: the same customers as before


def test_nobody_is_told_what_to_attempt_and_a_saved_world_goes_on():
    w = Ventures.take_over(pickle.loads(pickle.dumps(Commons(7, lr.STAFFED))))
    w.convene, w.assembly, w.listed = (1,), True, False
    text = w.rules("Dune 2") + w.view("Dune 2")
    assert "You can attempt anything" in text and "ATTEMPTS\n(none)" in text
    assert not [x for x in ("goods_cost", "advert", "machine", "road", "research", "for example") if x in w.state_words()]
    assert {"attempts", "backing", "speeches"} <= set(w.schema("Dune 2")["properties"]) and "offers" not in w.schema("Dune 2")["properties"]
    w.act("Dune 2", {"attempts": [{"title": str(i), "text": "x" * (1 if i else 2001)} for i in range(4)]})
    assert len(w.attempts) == 2


@pytest.mark.parametrize("seed", [1, 2])
def test_fifty_days_of_attempts_balance(seed):
    w, model = run.setup("long")
    w = Ventures.take_over(w)
    w.assembly, w.listed, w.convene = True, False, (10, 20)
    base, rng, kept = lawmaking(seed), random.Random(seed), {}

    def ask(payload):
        props = payload["json_schema"]["properties"]
        if set(props) == {"attempts"}:
            what = [{"what": rng.choice(list(run.CHANGES)), "who": rng.choice(["all", "Dune", "Nobody"]), "percent": rng.choice([-50, 30, 900]), "days": rng.randrange(9)} for _ in range(3)]
            return {"content": json.dumps({"attempts": [says(n, needs=rng.randrange(5, 40), chance=60, possible=rng.random() < 0.8, changes=what) for n in range(1, 400)]}), "tokens": 5, "prompt_tokens": 5}
        got = base(payload)
        if "attempts" in props:
            try:
                said = json.loads(got["content"])
            except ValueError:  # the scripted agents sometimes answer nonsense
                return got
            said["attempts"] = [{"title": "T", "text": "Do it."}] if rng.random() < 0.05 else []
            said["backing"] = [{"attempt": rng.randrange(1, 30), "amount": rng.choice([-5, 10, 30]), "from_account": rng.choice(["firm", "own"])}]
            return got | {"content": json.dumps(said)}
        return got

    w.judge, w.clerk, w.nature = sr.judge(ask), run.clerk(ask), run.nature(ask)
    lr.play(w, model, 50, dict.fromkeys(lr.MODELS, ask), kept.update, workers=1)
    w.audit()
    states = {a["state"] for a in w.attempts.values()}
    assert w.day == 51 and {"worked", "failed", "impossible"} <= states and "outcome" in run.digest(kept)


def test_nature_answers_only_the_firm_that_asked_and_remembers_it():
    w = fresh()
    assert "questions" not in w.schema("Dune 2")["properties"] and "QUESTIONS" not in w.rules("Dune 2")
    w.curious, seen = True, []

    def oracle(w, asked):
        seen.append(w.file_of_nature({}, asked))
        return [{"question": n, "answer": f"Answer {n}."} for n in range(1, len(asked) + 1) if n < 3], 10

    w.oracle = oracle
    w.act("Dune 2", {"questions": [{"text": f"Can we do {i}?"} for i in range(4)]})
    w.act("Birch boss", {"questions": [{"text": "What if?"}, {"text": "x" * 601}]})
    assert len(w.questions) == 3 and "ask nature anything" in w.rules("Dune 2")
    next_day(w)
    assert "QUESTION 3, by Birch boss of Birch:\nWhat if?" in seen[0] and "NEW ATTEMPTS" not in seen[0] and "HOW IT REALLY WORKS TODAY" in seen[0]
    assert "HOW IT REALLY WORKS TODAY" not in w.view("Dune 2") + w.rules("Dune 2") + w.file_of_nature({1: w.attempts[1]})
    assert "Can we do 1? ANSWER: Answer 2." in w.view("Dune 4") and "Answer 1." not in w.view("Birch boss") + w.file_of_state()
    assert [q["text"] for q in w.questions] == ["What if?"]  # unanswered, so it is read again
    next_day(w)
    assert "What if? ANSWER: Answer 1." in w.view("Birch boss") and "Stay consistent" in seen[1] and "Answer 2." in w.file_of_nature({2: w.attempts[1]})
