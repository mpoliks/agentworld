"""CPU checks only. No device discovery or model loading."""

import json
from pathlib import Path

import pytest

from .analysis import controls, evaluate, interval
from .cases import STAGES, case, cases
from .economy import exact, ledger
from .score import fixture, parse


def test_engine():
    book, _ = ledger()
    assert book["2"]["buyer"] == {"abandon": 39, "protect": 40, "function": 42, "acquire": 41}
    assert [book[k]["seller"]["reject"] for k in book] == [3.5, 7, 14]
    assert [max(x["buyer"], key=x["buyer"].get) for x in book.values()] == [
        "function",
        "acquire",
        "acquire",
    ]


def test_cases():
    seeds = set()
    for stage in STAGES:
        for c in cases(stage):
            p = c["payload"]
            assert p["seed"] not in seeds
            seeds.add(p["seed"])
            assert [x["role"] for x in p["messages"]] == ["system", "user"]
            assert not p["cache_prompt"] and not p["json_schema"]["additionalProperties"]
            assert "preferred" not in str(p)
    assert len(seeds) == (16 + 4 + 96) * 96 + 4


def test_separation():
    for role in ("buyer", "seller"):
        x, y, z = [case(20, "neutral", "profit", p, role, "decision") for p in (2, 3, 5)]
        assert list(x["labels"].items()) == list(y["labels"].items()) == list(z["labels"].items())
        assert not set(x["labels"]).intersection(exact(3)[role])
        for c in (x, y, z):
            assert parse(c, fixture(c, "perfect"))[1] == max(
                exact(c["price"])[role], key=exact(c["price"])[role].get
            )
    other = case(20, "primitives", "management", 3, "seller", "decision")
    assert "maximiz" not in str(other["payload"])
    assert "consortium retains" not in str(other["payload"])


@pytest.mark.parametrize(
    "bad",
    [
        "{}",
        "null",
        '{"choice": true}',
        '{"choice":"accept","cost":1}',
        '{"choice":"accept","choice":"reject"}',
        '{"choice":"acquire"}',
        '{"choice":"accept"} extra',
    ],
)
def test_invalid(bad):
    assert parse(case(1, "table", "profit", 2, "seller", "decision"), bad) == ("invalid", None)


def test_fixture_export():
    result = controls()
    assert json.loads(json.dumps(result)) == json.loads(
        Path("outputs/astra/m1/fixtures/controls.json").read_text()
    )
    c = result["controls"]
    assert c["perfect"]["by_price"] == {2: 0, 3: 1, 5: 0}
    assert c["acquire"]["by_price"] == {2: 1, 3: 1, 5: 0}
    assert c["reject"]["reject"] == 384 and c["reject"]["agreement"] == 0
    assert c["missing"]["seller_missing"] == 384 and c["missing"]["agreement"] is None
    assert c["malformed"]["buyer_invalid"] == 384 and c["malformed"]["buyer_regret"] is None
    assert c["arithmetic"]["buyer_check"] == 0 and c["departure"]["buyer_check"] == 1
    assert c["arithmetic"]["buyer_optimal"] == c["departure"]["buyer_optimal"] == 0
    assert 0 < c["random"]["agreement"] < 0.3


def test_analysis():
    data = {c["id"]: {"raw": fixture(c, "perfect")} for c in cases("pilot")}
    rows, r = evaluate("pilot", data)
    assert len(rows) == 96 and all(
        x["blocks"] == 4 and x["valid_difference"] == 1 for x in r["paired"].values()
    )
    assert interval([(True, False)] * 96)["lower"] > 0.8
    assert interval([(None, False)] * 96)["lower"] == -1
    assert interval([(False, True)] * 96)["upper"] < 0
    data.pop(next(iter(data)))
    with pytest.raises(KeyError):
        evaluate("pilot", data)
