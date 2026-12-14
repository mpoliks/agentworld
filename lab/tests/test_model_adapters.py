import json

import httpx
import pytest

from agentworld_lab.agents.model import ChatPolicy, ChoicePolicy
from agentworld_lab.models.base import ChatRequest, ChoiceRequest, ModelResponse
from agentworld_lab.models.jev import JevBackend
from agentworld_lab.models.openai_compat import OpenAICompatBackend

OBS = {"trader": "B0", "role": "buyer", "period": 1, "periods": 2, "round": 1,
       "rounds_per_period": 10, "price_min": 1, "price_max": 200, "next_unit": 120,
       "remaining_units": [120, 80], "units_traded_this_period": 0, "best_bid": None,
       "best_ask": 150, "your_standing_order": None, "trade_prices_this_period": [],
       "trade_prices_last_period": [], "trades_this_period": 0, "profit_so_far": 0.0,
       "last_result": "none", "improvement_rule": True}


def ok(text):
    return ModelResponse("k", True, text=text)


@pytest.mark.parametrize("text,expect", [
    ('{"action": "bid", "price": 90, "reason": "x"}', ("bid", 90, "ok")),
    ('```json\n{"action": "bid", "price": 90.0, "reason": "x"}\n```', ("bid", 90, "ok")),
    ('{"action": "pass", "price": null, "reason": "x"}', ("pass", None, "ok")),
    ('{"action": "buy", "price": 90}', ("pass", None, "parse_error")),
    ('{"action": "bid", "price": "ninety"}', ("pass", None, "parse_error")),
    ("I would bid 90", ("pass", None, "parse_error")),
])
def test_chat_parse(text, expect):
    a, status = ChatPolicy("b").parse(ok(text), OBS)
    assert (a.kind, a.price) == expect[:2] and status.startswith(expect[2])


def test_neutral_framing_relabels_everything():
    pol = ChatPolicy("b", framing="neutral")
    req = pol.request(OBS, "k", 1, True)
    blob = (req.system + req.user).lower()
    for word in ("bid", "ask", "buyer", "seller", "auction"):
        assert word not in blob, word
    a, status = pol.parse(ok('{"action": "offer_to_take", "price": 70, "reason": ""}'), OBS)
    assert (a.kind, a.price, status) == ("bid", 70, "ok")


def test_choice_options_keep_losing_prices_and_sampling_is_seeded():
    pol = ChoicePolicy("j", price_step=10)
    req = pol.request(OBS, "k", 1, True)
    assert "bid_190" in req.options  # above the unit's value: still offered
    assert "bid_190" not in req.meta["non_losing"]
    probs = {o: 0.0 for o in req.options}
    probs.update({"bid_50": 0.5, "bid_60": 0.5})
    resp = ModelResponse("k", True, text="bid_50", probabilities=probs)
    picks = {pol.parse(resp, OBS, seed)[0].price for seed in range(40)}
    assert picks == {50, 60}
    assert pol.parse(resp, OBS, 7) == pol.parse(resp, OBS, 7)


def _mock(backend, handler):
    backend._client = httpx.Client(base_url=backend.base_url,
                                   transport=httpx.MockTransport(handler))


def test_openai_compat_request_and_think_stripping():
    seen = {}

    def handler(req):
        seen.update(json.loads(req.content))
        return httpx.Response(200, json={
            "model": "qwen3:8b",
            "choices": [{"message": {"content": '<think>value 120, ask 150</think>{"action":"bid","price":100,"reason":"r"}'}}],
            "usage": {"prompt_tokens": 400, "completion_tokens": 30}})

    be = OpenAICompatBackend("local", "qwen3:8b")
    _mock(be, handler)
    req = ChatRequest("k", "sys", "user", {"type": "object"}, seed=42)
    r = be.complete_many([req])[0]
    assert seen["seed"] == 42 and seen["response_format"]["type"] == "json_schema"
    assert seen["messages"][0] == {"role": "system", "content": "sys"}
    assert r.ok and r.text.startswith("{") and r.reasoning == "value 120, ask 150"
    assert (r.input_tokens, r.output_tokens, r.usd) == (400, 30, 0.0)


def test_openai_compat_server_error_is_recorded_not_raised():
    be = OpenAICompatBackend("local", "m")
    _mock(be, lambda req: httpx.Response(503, json={"error": "loading"}))
    r = be.complete_many([ChatRequest("k", "s", "u", {}, seed=1)])[0]
    assert not r.ok and "503" in r.error


def test_jev_wire_format():
    seen = {}

    def handler(req):
        assert req.url.path == "/v1/systemone"
        seen.update(json.loads(req.content))
        return httpx.Response(200, json={
            "model": "jev-1.13.0",
            "answers": {"move": {"type": "choice", "choice": "pass", "confidence": 0.6,
                                 "probabilities": {"pass": 0.6, "bid_50": 0.4}}},
            "usage": {"input_tokens": 900, "output_tokens": 1}})

    be = JevBackend("jev", base_url="http://jev.test")
    _mock(be, handler)
    r = be.complete_many([ChoiceRequest("k", {"s": 1}, "move", "choose",
                                        {"pass": "wait", "bid_50": "bid 50"}, seed=3)])[0]
    q = seen["questions"]["move"]
    assert q["type"] == "choice" and set(q["criteria"]) == {"pass", "bid_50"}
    assert r.ok and r.text == "pass" and r.probabilities["bid_50"] == 0.4
    assert r.input_tokens == 900


def test_jev_rejects_too_many_options():
    be = JevBackend("jev", base_url="http://jev.test")
    r = be.complete_many([ChoiceRequest("k", {}, "q", "i", {f"o{i}": "" for i in range(300)}, 1)])[0]
    assert not r.ok and "255" in r.error
