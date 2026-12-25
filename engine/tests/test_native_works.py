import pickle
import shutil
import subprocess

import pytest

from scripts.swarm.native import problems
from scripts.swarm.native.homes import scripted
from scripts.swarm.native.works import Works

BOXED = shutil.which("unshare") and subprocess.run(["unshare", "-n", "-m", "-p", "true"], capture_output=True, check=False).returncode == 0
box = pytest.mark.skipif(not BOXED, reason="needs a machine on which the box can be closed")


def world(answers=()):
    w = Works(5, reach=10)
    w.ran.update({(p, c): r for p, c, r in answers})
    return w


def pair(w):
    a, b = w.alive()[:2]
    p, q = w.body(a)[0], w.body(b)[0]
    q.at = p.at
    return p, q


def test_answers_are_checked_exactly():
    ok = {"caps": [[0] * 8, [1] + [0] * 7], "lines": [[0, 0], [1, 1], [2, 1]], "gaps": [1, 2, 4], "steps": [1, 2, 4]}
    bad = {"caps": [[0] * 8, [1] * 8, [2] * 8], "lines": [[0, 0], [2, 1], [4, 2]], "gaps": [1, 2, 3], "steps": [1, 3, 5]}
    for k, v in problems.PROBLEMS.items():
        assert v["check"](ok[k]) == len(ok[k]) and v["check"](ok[k] * 2) == len(ok[k])  # an entry given twice counts once
        for x in (bad[k], [0.5], "no", {"a": 1}, [True], [[1, 2, 3]], [10**9]):
            with pytest.raises(ValueError):
                v["check"](x)


@box
def test_nothing_gets_out_of_the_box():
    for code in ("while 1: pass", 'while 1: print("x"*999)', "x=bytearray(10**9)", 'open("/dev/shm/x","w").write("a")', 'import socket;socket.create_connection(("1.1.1.1",53),2)',
                 "import signal;signal.signal(signal.SIGXCPU,signal.SIG_IGN)\nwhile 1: pass", "x" * 3000):  # fmt: skip
        assert problems.run(code)[1], code
    assert problems.run('import os;print(os.listdir("/home"),os.listdir("/root"),len(os.environ)<3)') == ("[] [] True\n", "")


@box
def test_a_plain_first_try_yields_nothing_and_there_is_a_way_up():
    for k, v in problems.PROBLEMS.items():
        assert problems.score(k, problems.GREEDY[k]) == (v["low"], "")
        assert v["low"] < problems.score(k, problems.BETTER[k])[0] <= v["high"]


def test_a_work_yields_by_its_answer_and_the_best_one_counts():
    w = world([("gaps", "a", (23, "")), ("gaps", "b", (20, "")), ("gaps", "c", (0, "wrong"))])
    p, _ = pair(w)
    w.act(p.name, {"program": {"problem": "gaps", "code": "a"}, "work": 1}, 1.0)
    assert w.gain(1) == 600 and any(r["kind"] == "refused" for r in w.log)  # one piece of work a day
    have = p.swarm.has["chalk"]
    w.end_day()
    assert p.swarm.has["chalk"] > have - 1200 + 600 and [r["got"] for r in w.log if r["kind"] == "yield"] == [600]
    w.act(p.name, {"program": {"problem": "gaps", "code": "b"}}, 1.0)
    w.end_day()
    w.act(p.name, {"program": {"problem": "gaps", "code": "c"}}, 1.0)
    assert w.best(p.swarm, "gaps") == 1 and w.gain(2) == 0 and len(w.works) == 2 and "wrong" in p.news[-1]
    w.audit()


def test_a_work_handed_on_is_held_by_both_and_a_deal_that_fails_leaves_no_copy():
    w = world([("gaps", "a", (23, ""))])
    p, q = pair(w)
    w.act(p.name, {"program": {"problem": "gaps", "code": "a"}}, 1.0)
    w.act(p.name, {"offers": [{"to": "anyone", "give": [{"what": "work 1", "units": 1}], "want": [{"what": "amber", "units": 2}], "times": 1, "note": ""}]}, 1.0)
    w.end_day()  # an offer stands open from the next morning
    amber = p.swarm.has["amber"]
    w.freight = lambda a, z: 10**9
    w.act(q.name, {"answers": [1]}, 1.0)
    assert not q.swarm.has["work 1"]
    w.act(p.name, {"give": [{"to": q.name, "things": [{"what": "work 1", "units": 1}]}]}, 1.0)
    assert not q.swarm.has["work 1"] and p.swarm.has["work 1"] == 100
    del w.freight
    w.act(q.name, {"answers": [1]}, 1.0)
    assert q.swarm.has["work 1"] == p.swarm.has["work 1"] == 100 and p.swarm.has["amber"] == amber + 200
    w.audit()
    w.end_day()
    assert sum(r["kind"] == "yield" for r in w.log) == 3


def test_who_leaves_takes_a_copy_and_a_game_can_be_saved():
    w = world([("gaps", "a", (23, ""))])
    p, _ = pair(w)
    old = p.swarm
    w.act(p.name, {"program": {"problem": "gaps", "code": "a"}}, 1.0)
    w.act(p.name, {"leave": "alone"}, 1.0)
    assert p.swarm is not old and p.swarm.has["work 1"] == old.has["work 1"] == 100
    w.end_day()
    w = pickle.loads(pickle.dumps(w))
    w.end_day()
    w.audit()


def test_members_see_their_own_works_and_not_those_of_others():
    w = world([("gaps", "print(12345)", (23, ""))])
    p, q = pair(w)
    w.act(p.name, {"program": {"problem": "gaps", "code": "print(12345)"}}, 1.0)
    w.act(q.name, {"study": "gaps"}, 1.0)
    assert "print(12345)" in w.view(p.name) and "print(12345)" not in w.view(q.name) and "finds 23" not in w.view(q.name)
    text = w.rules().split("PROBLEMS AND WORKS")[1].lower()
    assert not any(x in text for x in ("trade", "sell", "price", "share", "secret", "patent", "market"))


def test_the_world_with_homes_still_runs_under_it():
    w = Works(3)
    scripted(w, days=6, trade=True)
    w.audit()
