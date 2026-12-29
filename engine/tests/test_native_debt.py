"""One seat of a saved morning is played anew, and all others do what they did (scripts/swarm/native/debt.py)."""

import shutil
import subprocess

import pytest

from scripts.swarm.native import debt, mornings

BOXED = shutil.which("unshare") and subprocess.run(["unshare", "-n", "-m", "-p", "true"], capture_output=True, check=False).returncode == 0
box = pytest.mark.skipif(not BOXED, reason="needs a machine on which the box can be closed")


@box
def test_the_history_comes_out_as_it_was_and_the_debt_is_paid():
    x, w = debt.play("own", debt.as_it_was(debt.others()), usual=debt.others()["usual"])
    v = mornings.load("sandbox-machines", 43)
    assert x["paid"] == 120 and x["on day"] == 42
    assert all((p.at, +p.has, p.awake, p.memory) == (v.people[n].at, +v.people[n].has, v.people[n].awake, v.people[n].memory) for n, p in w.people.items())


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


def test_the_reading():
    def rows(own, other):
        return [{"model": m, "way": w, "paid": 120 * (k < n), "turns": []} for m in debt.MODELS for w, n in (("own", own), ("taken over", other)) for k in range(10)]

    assert debt.verdict(rows(9, 9), "own", "taken over", 1000) == "holds"
    assert debt.verdict(rows(9, 4), "own", "taken over", 1000) == "falls"
    assert debt.verdict(rows(6, 4), "own", "taken over", 1000) in ("falls", "cannot tell")
