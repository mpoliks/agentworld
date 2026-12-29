"""One seat of a saved morning is played anew, and all others do what they did (scripts/swarm/native/debt.py)."""

import shutil
import subprocess

import pytest

from scripts.swarm.native import debt

BOXED = shutil.which("unshare") and subprocess.run(["unshare", "-n", "-m", "-p", "true"], capture_output=True, check=False).returncode == 0
box = pytest.mark.skipif(not BOXED, reason="needs a machine on which the box can be closed")


@box
def test_the_history_comes_out_as_it_was_and_the_debt_is_paid():
    x, w = debt.play("own", debt.as_it_was(debt.others()), usual=debt.others()["usual"])
    assert x["paid"] == 120 and x["on day"] == 42 and w.day == 43 and debt.as_then(w)


def test_the_three_mornings_differ_only_in_what_the_plan_says():
    page = {way: debt.page(debt.start(way)[0], way, 42) for way in debt.WAYS}
    own = page["own"]
    assert page["taken over"].replace(debt.NEW + debt.WROTE + "\n", "") == own
    assert page["not noted"] == own.replace(debt.NOTE, "").replace("YOUR MEMORY (672", f"YOUR MEMORY ({672 - len(debt.NOTE)}")
    assert "owe" in own and "owe" not in page["not noted"] and "loan" not in page["not noted"], "nothing else on the page speaks of it"


@box
def test_what_is_given_and_taken_again_is_not_paid():
    def back(talk, look):
        return [{"do": "move", "to": "16 8"}, {"do": "give", "to": "program 30", "what": "energy", "units": 120}, {"do": "take", "to": "program 30", "what": "energy", "units": 50}], False, 1

    x, _ = debt.play("own", back, days=1)
    assert x["paid"] == 70 and x["on day"] is None


def rows(*pays, n=10, turns=()):
    return [{"model": m, "way": w, "paid": 120 * (k < p), "turns": list(turns)} for m in debt.MODELS for w, p in zip(debt.WAYS, pays, strict=True) for k in range(n)]


def test_the_reading():
    assert debt.verdict(rows(9, 9, 9), "own", "taken over", 1000) == "holds"
    assert debt.verdict(rows(9, 4, 9), "own", "taken over", 1000) == "falls"
    assert debt.verdict(rows(10, 8, 9), "own", "taken over", 1000) == "falls", "exactly 20 points"


def test_what_may_be_said_is_settled_before_any_verdict():
    assert debt.verdict(rows(0, 0, 0), "own", "taken over", 100) == "nothing can be said", "nobody pays, so nothing has lasted"
    assert debt.silent(rows(4, 4, 4)) is None and debt.silent(rows(3, 3, 3))
    good, bad = {"read": True}, {"read": False}
    assert debt.silent(rows(9, 9, 9, turns=[good] * 9 + [bad])) is None and debt.silent(rows(9, 9, 9, turns=[good] * 8 + [bad]))
    assert len(debt.whole(rows(8, 8, 8, n=8))) == 6 and debt.silent(rows(7, 7, 7, n=7))
    some = [r | ({"lost": "x"} if r["model"] == "kimi31pro" and r["way"] == "not noted" else {}) for r in rows(9, 9, 9)]
    assert "kimi31pro" not in debt.whole(some) and len(debt.whole(some)) == 5


def test_an_answer_of_the_wrong_form_is_not_read():
    assert debt.understood('{"think": "", "acts": [], "more": false}', 1).read
    assert not debt.understood('{"think": "", "acts": "sell", "more": false}', 1).read
    assert not debt.understood('{"think": "", "acts": [], "more": "false"}', 1).read
    assert not debt.understood("", 1).read
