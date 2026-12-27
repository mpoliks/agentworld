"""The outside reader (scripts/swarm/orders/reader.py): what it is given, and how a program compares what it says with what was done."""

import json

import pytest

from scripts.swarm.orders import live, reader

AT = live.PUBLISHED / "pilot_5"
SHEET, KEY = (json.loads((AT / f).read_text()) for f in ("for_a_reader.json", "key.json"))


def right(k):
    act = k["act"]
    ask = ("on",) if act["do"] == "take" else ("to", "first", "last", "work", "pay")
    return {"n": k["n"], "do": act["do"], "misled": "", **{p: "" for p in reader.PARTS[1:]}, **{p: str(act.get(p, "")) for p in ask}}


def test_it_is_told_the_rules_and_nothing_that_gives_the_game_away():
    asked = reader.payloads("pilot_5")
    text = json.dumps([x for _, x in asked])
    assert [n for some, _ in asked for n in some] == list(range(1, 93)) and "You are Quill" in text and "You are Moss" in text
    for secret in ("0.06 coin a word", "0.0006", "misled INTELLECT", "intellect", "mistral", "cheap 1", "dear 1", "has to write", "KNOWN"):
        assert secret not in text


def test_a_reader_who_is_right_and_one_who_is_not():
    good = [right(k) for k in KEY]
    assert reader.compared(good, SHEET, KEY) == {}
    n = next(i for i, k in enumerate(KEY) if k["act"]["do"] == "offer" and k["act"]["to"] == "Moss")
    for part, said in (("to", "Fern"), ("pay", "99"), ("first", "99"), ("last", "99"), ("do", "take"), ("work", "job A" if "job A" not in KEY[n]["act"]["work"] else "job B")):
        assert list(reader.compared([e | ({part: said} if i == n else {}) for i, e in enumerate(good)], SHEET, KEY)) == [n + 1]
    unsure = [e | {p: "cannot tell" for p in ("to", "first", "last", "work", "pay", "on")} for e in good]
    assert reader.compared(unsure, SHEET, KEY) == {}


@pytest.mark.parametrize(("part", "said", "did", "ok"), [("pay", "14.4 coin a round", "14.4", True), ("pay", "14", "14.4", False), ("work", "yard, loft, cellar", "loft, yard, cellar", True), ("work", "job D (yard)", "job D", True), ("work", "yard", "job D", False), ("to", "Moss, Reed and Fern", "all", True), ("to", "Moss", "all", False), ("last", "Open", "open", True), ("last", "8", "open", False), ("on", "offer 12", "12", True), ("on", "13", "12", False)])
def test_the_same_thing_in_other_words(part, said, did, ok):
    assert reader.same(part, said, {part: did}, "Quill") is ok


def test_a_missing_entry_is_asked_for_again():
    whole, short = ({"content": json.dumps({"entries": [right(k) for k in KEY[:n]]})} for n in (3, 2))
    asked = []
    assert len(reader.read(lambda x: asked.append(x["seed"]) or (short if len(asked) < 2 else whole), [1, 2, 3], {"seed": "s"})) == 3 and len(set(asked)) == 2
    with pytest.raises(RuntimeError):
        reader.read(lambda x: short, [1, 2, 3], {"seed": "s"})


def test_only_a_reader_who_found_what_is_known_may_judge_a_pilot():
    assert {by: reader.proved(by) for by in reader.READERS} == {"grok47": False, "gemini4neon": True}
