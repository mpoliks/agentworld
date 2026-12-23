import json

from scripts.swarm.firms import pilot, pilot2


def solver(wrong=()):
    answers = {json.dumps(q["payload"], sort_keys=True): q for q in pilot2.questions("qwen4")}

    def ask(payload):
        q = answers[json.dumps(payload, sort_keys=True)]
        said = "nothing" if q["id"] in wrong else json.dumps({"answer": q["answer"]})
        return {"content": said, "tokens": 5}

    return ask


def test_new_questions_are_clearer_and_different():
    new, old = pilot2.questions("gptoss-high"), pilot.questions()
    assert len(new) == 80 == len({q["id"] for q in new}) == len({q["payload"]["seed"] for q in new})
    text = [q["payload"]["messages"][1]["content"] for q in new]
    assert (
        not any("pay in total?" in t for t in text)
        and sum("two suppliers in total" in t for t in text) == 8
    )
    before = {q["payload"]["messages"][1]["content"] for q in old if q["kind"] == "split"}
    assert not before & set(text)
    assert {q["payload"]["chat_template_kwargs"]["reasoning_effort"] for q in new} == {"high"}
    assert (
        pilot.SAMPLING["chat_template_kwargs"]["reasoning_effort"] == "low"
    )  # the first check is untouched


def test_pass_marks():
    assert pilot2.check("qwen4", solver())["pass"]
    ids = [q["id"] for q in pilot2.questions("qwen4")]
    own = [i for i in ids if i.startswith("own-account")]
    rest = [i for i in ids if not i.startswith("own-account")]
    assert pilot2.check("qwen4", solver(own[:2] + rest[:6]))["pass"]
    assert not pilot2.check("qwen4", solver(own[:3]))["pass"]
    assert not pilot2.check("qwen4", solver(rest[:9]))["pass"]
