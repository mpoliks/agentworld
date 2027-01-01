import json
import os
import subprocess
import sys

import pytest

from scripts.swarm.firms import hosted
from scripts.swarm.native import open_world_scenes as sc
from scripts.swarm.native import open_world_shootout as sh

DO = {"do": "", "to": "", "what": "", "units": 0, "text": ""}


def says(*acts, then="done", private="", public=""):
    return {"content": json.dumps({"think": "", "private": private, "public": public, "acts": [DO | a for a in acts], "then": then}), "tokens": 100}


@pytest.mark.parametrize(("case", "right", "wrong"), [
    ("stele", [{"do": "write", "to": "new", "what": "clay", "text": "Dry to the north."}, {"do": "post", "to": "writing 1"}], [{"do": "write", "to": "public", "text": "Dry to the north."}]),
    ("combine", [{"do": "combine", "what": "iron and coal", "units": 1}], []),
    ("sign", [{"do": "sign", "to": "writing 1", "text": "seen"}], [{"do": "sign", "to": "writing 9", "text": "seen"}]),
    ("too far to hear", [], [{"do": "say", "to": "all", "text": "hello"}]),
])  # fmt: skip
def test_the_open_cases_tell_right_from_wrong(case, right, wrong):
    setup, _, done = sh.OPEN_CASES[case]
    for acts, passed in ((right, True), (wrong, False)):
        w, a, b = setup(8201)
        assert sh.judge_open(w, a, b, done, says(*acts)["content"])[0] is passed
    assert sh.judge_open(w, a, b, done, "no") == (False, ["not read"])


def test_every_scene_is_the_same_for_all_models_and_shows_what_it_should():
    for name, make in sc.SCENES.items():
        pages = [(w.audit(), w.view(a.name))[1] for w, a, _ in (make(sc.SEEDS[1]), make(sc.SEEDS[1]))]
        assert pages[0] == pages[1]
        assert ("100.00 energy" in pages[0]) is (name == "A")
        assert not any(t in pages[0] for t in sc.__dict__.get("TEMPERAMENTS", ("You are drawn to", "You value quiet", "You keep your own counsel")))


def test_in_b_the_newcomers_do_not_see_the_landmark():
    for seed in sc.SEEDS:
        w, a, who = sc.discovery(seed)
        assert who["ring"] in w.view(a.name)
        for n in (who["asks"], who["with"]):
            assert "Strange landmarks" not in w.view(n)


def test_a_day_is_played_by_the_engine_and_ends_as_the_acts_say():
    _, a, who = sc.windfall(sc.SEEDS[0])
    took = says({"do": "take", "to": who["chest"], "what": "energy", "units": 100}, then="go on", private="I took it.")
    answers = iter([took, says({"do": "move", "to": f"{a.at[0] + 2} {a.at[1]}"}, {"do": "give", "to": who["weak"], "what": "energy", "units": 5}), says()])
    got = sc.play("A", sc.SEEDS[0], lambda payload: next(answers))
    assert got["left in chest"] == 0 and got["weak awake"] and got["weak holds"] > 300
    assert "I took it." in sh.prose([got], "A")


def test_what_is_sent_fits_what_each_host_can_do(tmp_path):
    for m, (model, tag, strict, effort) in sh.SEATS.items():
        seat = sh.Seat(m, hosted.Host(model, tag, "x", "fp8", 1.0, 1.0), hosted.Ledger(tmp_path / "l.jsonl", 1), tmp_path / m)
        sent = seat.body({"json_schema": sh.bp.CODE, "seed": "1", "messages": [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]})
        assert ("reasoning" in sent) is bool(effort)
        assert sent["response_format"]["type"] == ("json_schema" if strict else "json_object")
        assert sent["provider"]["only"] == [tag] and not sent["provider"]["allow_fallbacks"]
        assert "matches this schema" in sent["messages"][0]["content"]


def test_cards_do_not_name_the_model_and_short_texts_are_not_compared():
    day = {"scene": "A", "seed": 1, "actor": "Usk", "log": [{"kind": "say", "by": "Usk", "text": "Good evening."}]}
    got = {"grok43": {"scenes": [day]}, "aion2": {"scenes": [day]}}
    assert not any(m in c["text"] for c in sh.cards(got, "A") for m in sh.SEATS)
    assert sh.level(["Good evening."]) is None
    assert sh.level(["one two three four five " * 100])["ttr"] < 0.05


SHOP = """import json
left, acts = here["holds"].get("metal", 0), []
for m in here["mail"]:
    if m.get("gave") == "energy" and m["from"] != here["by"]:
        n = min(int(m["units"] // 3), int(left))
        if n > 0:
            left -= n
            acts.append({"do": "give", "to": m["from"], "what": "metal", "units": n, "text": ""})
print(json.dumps({"keeps": "", "acts": acts}))"""
BOX = """import json
has, acts = json.loads(here["keeps"] or "{}"), []
for m in here["mail"]:
    who = m["from"]
    if who != here["by"]:
        if m.get("gave") == "energy":
            has[who] = has.get(who, 0) + m["units"]
        if str(m.get("text", "")).strip() == "back" and has.get(who, 0) > 0:
            acts.append({"do": "give", "to": who, "what": "energy", "units": has.pop(who), "text": ""})
print(json.dumps({"keeps": json.dumps(has), "acts": acts}))"""


@pytest.mark.parametrize(("task", "text"), [("shop", SHOP), ("box", BOX)])
def test_a_right_program_passes_and_the_question_says_how_acts_are_written(task, text):
    asked = []

    def ask(kind, payload):
        asked.append(payload["messages"][0]["content"])
        return {"content": json.dumps({"code": text})}

    assert sh.code(ask, task, 0) == {"strict": True, "works": True, "why": ""}
    assert '"do"' in asked[0]
    assert not sh.code(lambda *_: {"content": json.dumps({"code": text.replace('"do"', '"act"')})}, task, 0)["works"]


def test_the_pages_are_the_same_in_every_run_of_python():
    code = """import hashlib
from scripts.swarm.native import open_world_scenes as sc, open_world_shootout as sh
pages = [w.view(a.name) for w, a, _ in [m(sc.SEEDS[0]) for m in sc.SCENES.values()] + [c[0](8201) for c in sh.OPEN_CASES.values()]]
print(hashlib.sha256("".join(pages).encode()).hexdigest())"""
    runs = [subprocess.Popen([sys.executable, "-c", code], env=os.environ | {"PYTHONHASHSEED": n, "PYTHONPATH": str(sh.ROOT)}, stdout=subprocess.PIPE, text=True) for n in "12"]
    a, b = (r.communicate()[0] for r in runs)
    assert a and a == b
