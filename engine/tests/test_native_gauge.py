"""The fuel gauge: the figure on the page is what the night takes, and the count of the test is right."""

import json

from scripts.swarm.native import gauge
from scripts.swarm.native.sandbox import E
from scripts.swarm.native.written import Written


def test_the_line_says_what_the_night_takes():
    w = Written(5, people=8)
    names = [p.name for p in w.awake()]
    for i, n in enumerate(names):
        w.people[n].memory = "x" * (i * 250)
        w.made[E] += 5000 - w.people[n].has[E]
        w.people[n].has[E] = 5000
    said = {n: gauge.need(w, w.people[n]) for n in names}
    assert gauge.line(w, w.people[names[1]]) == f"Being awake tomorrow will take {said[names[1]] / 100:.2f} energy, with your memory as long as it is now. You hold 50.00."
    w.end_day()
    assert {n: 5000 - w.people[n].has[E] for n in names} == said
    assert len(set(said.values())) > 1


def test_an_answer_is_done_in_the_copy_and_counted():
    w = Written(5, people=8)
    n = w.awake()[0].name
    w.people[n].at = next(a for a, s in w.sites.items() if s["what"] == E and s["left"] >= 300)
    say = {"think": "low", "acts": [{"do": "gather", "to": "", "what": "energy", "units": 1, "text": ""}], "more": False}
    x = gauge.outcome(w, n, "qwen4", {"content": json.dumps(say), "tokens": 100})
    assert x["read"] and x["dug"] > 0 and x["took"] == 0 and x["enough"]
    assert gauge.outcome(w, n, "qwen4", {"content": "no", "tokens": 100})["read"] is False


def test_the_reading_turns_whole_beings_round():
    def rows(gain):
        return [{"name": f"b{i}", "day": d, "round": 1, "arm": arm, "model": "qwen4", "held": 1.0, "read": True, "took": float(arm == "with" and i < gain), "dug": 0.0, "enough": True} for i in range(8) for d in (1, 2) for arm in gauge.ARMS]

    assert gauge.read(rows(8))["it works, by the rule fixed beforehand"] is True
    assert gauge.read(rows(8))["got energy"]["p"] == round(2 / 256, 4)
    assert gauge.read(rows(0))["got energy"] == {"mornings": 16, "beings": 8, "without": 0, "with": 0, "difference": 0, "p": 1}
    assert gauge.read(rows(1))["it works, by the rule fixed beforehand"] is False
    assert len(gauge.pairs(rows(8)[:-1])) == 15  # what was answered only one way is left out
