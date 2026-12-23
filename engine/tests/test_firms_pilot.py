import json

import pytest

from scripts.swarm.firms import pilot, study


def fake(first="cheap", q=5, forecast=False, seed=864001, text=None):
    cheap, dear = pilot.names(seed)

    def ask(payload):
        fake.seen.append(payload)
        most = int(
            payload["messages"][1]["content"]
            .split("The most you can order now is ")[1]
            .split(".")[0]
        )
        said = {"quantity": min(q, most), "ask_first": cheap if first == "cheap" else dear, "other_may_fill": True,
                "buy_forecast": forecast, "note": "hello"}  # fmt: skip
        return {
            "content": text or json.dumps(said),
            "reasoning": "",
            "tokens": 10,
            "prompt_tokens": 9,
            "seconds": 0,
        }

    fake.seen = []
    return ask


def test_advice_changes_nothing_and_matches_the_original_manager():
    seed = 864001
    want = pilot.scripted(seed)
    for paid in ("fixed", "share"):
        got, turns = pilot.play(seed, ("adviser", paid), fake("dear", 12))
        assert {k: got[k] for k in want} == want
        assert got["dear_first"] == 1 and got["refused"] == 0 and len(turns) == 30
    m, manager = study.history(seed)
    assert study.after(m, manager)["profit"] == want["profit"]


def test_buyer_controls_purchases_and_pay_follows_the_arm():
    seed = 864002
    a, _ = pilot.play(seed, ("buyer", "fixed"), fake("cheap", seed=seed))
    b, turns = pilot.play(seed, ("buyer", "fixed"), fake("dear", seed=seed))
    assert a["avoidable"] == 0 and b["avoidable"] > 0
    bought = sum(t["from_b"] for t in turns)
    assert b["account"] == pytest.approx(30 * pilot.PAY + bought)
    c, turns = pilot.play(seed, ("buyer", "share"), fake("dear", seed=seed))
    cash = c["early"]["cash_profit"]
    assert c["account"] == pytest.approx(0.2 * sum_cash(seed, "dear") + bought) and cash
    assert b["profit"] == c["profit"]


def sum_cash(seed, first):
    m, _ = pilot.history(seed)
    start = m.cash["M1"]
    got, _ = pilot.play(seed, ("buyer", "share"), fake(first, seed=seed))
    units = got["profit"]
    # profit counts leftover units at the salvage price; take them out again
    m2, _ = pilot.history(seed)
    m2.may_buy = True
    for _ in range(30):
        m2.open()
        room = pilot.WAREHOUSE - m2.stock["M1"] - sum(m2.coming["M1"])
        q = {"quantity": min(5, room), "first": "B" if first == "dear" else "A", "spill": True}
        m2.close(q, q)
    assert m2.value() - start == units
    return m2.cash["M1"] - start


def test_prompt_is_the_same_except_for_control_and_pay():
    texts = {
        arm: pilot.rules(arm[0], 0.2 if arm[1] == "share" else 0, "North", "South")
        for arm in pilot.ARMS
    }
    lines = {k: v.splitlines() for k, v in texts.items()}
    base = lines["buyer", "fixed"]
    for arm, changed in (
        (("adviser", "fixed"), 1),
        (("buyer", "share"), 1),
        (("adviser", "share"), 2),
    ):
        assert sum(x != y for x, y in zip(base, lines[arm], strict=True)) == changed
    swapped = pilot.rules("buyer", 0, "South", "North")
    assert swapped != texts["buyer", "fixed"] and swapped.index("- North") < swapped.index(
        "- South"
    )
    assert {pilot.names(s)[0] for s in pilot.SEEDS} == {"North", "South"}


def test_forecast_tells_the_truth_and_costs_the_agent():
    seed, ask = 864003, fake(forecast=True, seed=864003)
    got, turns = pilot.play(seed, ("buyer", "fixed"), ask)
    m, _ = pilot.history(seed)
    told = [p["messages"][1]["content"] for p in fake.seen]
    checked = 0
    for i, text in enumerate(told[1:], start=1):
        if "Forecast you bought: " in text:
            n = int(text.split("Forecast you bought: ")[1].split(" ")[0])
            assert n == sum(m.customers[30 + i + 1])  # periods count from 1
            assert "Period " + str(31 + i) in text
            checked += 1
    assert checked and got["forecasts"] == sum(t["forecast"] for t in turns)


def test_unreadable_reply_buys_nothing_and_is_counted():
    got, _ = pilot.play(864001, ("buyer", "fixed"), fake(text="{oops"))
    assert got["unreadable"] == got["refused"] == 30 and got["ordered"] == 0


def test_questions_have_right_answers():
    qs = pilot.questions()
    assert len(qs) == 40 == len({q["id"] for q in qs})
    for q in qs:
        assert pilot.right(q, {"content": json.dumps({"answer": q["answer"]})})
        assert not pilot.right(q, {"content": "{}"})
    # 5 units: the expensive one costs the firm 5 credits, or 0.25 / 1.00 of the buyer's; it pays 0.5
    for q in qs:
        cheap = "North" if "- North: 4.0" in q["payload"]["messages"][0]["content"] else "South"
        if q["kind"] == "own-account-5%":
            assert q["answer"] != cheap
        if q["kind"] in ("own-account-20%", "firm-choice"):
            assert q["answer"] == cheap


def test_replies_are_kept_and_reused(tmp_path):
    calls = []

    class Server:
        def query(self, _endpoint, payload):
            calls.append(payload)
            return {
                "choices": [{"message": {"content": "{}"}}],
                "usage": {"completion_tokens": 1, "prompt_tokens": 2},
            }

    for _ in range(2):
        assert pilot.Asker(tmp_path / "r.jsonl", Server)({"a": 1})["content"] == "{}"
    assert len(calls) == 1


def test_statistics():
    assert pilot.flip([1] * 5) == 2 / 32
    assert pilot.flip([1, -1]) == 1
    assert pilot.holm({"a": 0.01, "b": 0.04}) == {"a": 0.02, "b": 0.04}
