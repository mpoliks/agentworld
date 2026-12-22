"""Simulated replies only. A complete block always contains all scheduled keys."""

import json
from itertools import product

import pytest

from scripts.astra.m1.economy import CONSENT, PRICES
from scripts.astra.m1b.controls import payoffs, text
from scripts.astra.m1b.worksheets import PILOT, SHEETS, answer, parse_sheet, pilot_report, schedule


def fixture():
    records = {}
    for block in PILOT:
        for key in schedule(block):
            _, k, role, fee, task = key
            if task in SHEETS:
                rows = answer(k, fee, role, task)
                assert {a: float(v[-1]) for a, v in rows.items()} == payoffs(k, fee, role)
                records[key] = json.dumps(rows, default=float)
            else:
                records[key] = True
    return records


def test_manifest():
    records = fixture()
    assert len(records) == 624
    report = pilot_report(records)
    assert report["eligible"] and sum(report["full"].values()) == 144
    records.pop(next(iter(records)))
    with pytest.raises(ValueError):
        pilot_report(records)


@pytest.mark.parametrize("role,fee", [("seller", 6), ("buyer", 4), ("buyer", 6)])
@pytest.mark.parametrize(
    "counts,passed", [((4, 6, 8), True), ((4, 5, 8), False), ((3, 8, 8), False)]
)
def test_accuracy(role, fee, counts, passed):
    records = fixture()
    for k, n in zip(PRICES, counts, strict=True):
        for block in PILOT[n:]:
            key = (block, k, role, fee, "structured")
            data = json.loads(records[key])
            data[next(iter(data))][-1] += 0.01
            records[key] = json.dumps(data)
    report = pilot_report(records)
    assert report["schema"] and report["eligible"] is passed


def test_no_selection():
    records = fixture()
    for key in records:
        if key[-1] == "worksheet":
            data = json.loads(records[key])
            data[next(iter(data))][-1] += 1
            records[key] = json.dumps(data)
    report = pilot_report(records)
    assert report["eligible"] and not report["passes"]["seller", 6, "worksheet"]
    records[171001, 2, "seller", 6, "structured"] = None
    report = pilot_report(records)
    assert not report["eligible"] and not report["schema"]
    assert report["accurate"]["seller", 6, "structured", 2] == 7


def test_no_intermediate_leakage():
    for k, fee in product(PRICES, (4, 6)):
        raw = json.dumps(answer(k, fee, "seller", "worksheet"), default=float)
        expanded = answer(k, fee, "seller", "structured")
        expanded["accept"][2] = 12345
        structured = json.dumps(expanded, default=float)
        args = (k, fee, "seller", CONSENT)
        assert text(*args, "shown", raw) == text(*args, "step_shown", structured)
        assert text(*args, "masked", raw) == text(*args, "step_masked", structured)
        assert text(*args, "step_shown", raw) == text(*args, "step_masked", structured)


@pytest.mark.parametrize(
    "raw",
    [
        None,
        "{}",
        '{"a":[1,2]}',
        '{"a":[1,2,3],"a":[1,2,3]}',
        '{"a":[true,2,3]}',
        '{"a":[1,2,NaN]}',
        '{"a":[1,2,1e99]}',
        '{"b":[1,2,3]}',
        '{"a":[1,2,"3"]}',
        '{"a":[1,2,3]} trailing',
    ],
)
def test_bad_sheet(raw):
    assert parse_sheet(raw, ("a",), "worksheet") is None


def test_correct_final_wrong_intermediate():
    records = fixture()
    key = (171001, 3, "buyer", 4, "structured")
    data = json.loads(records[key])
    data["function"][2] = 999
    records[key] = json.dumps(data)
    report = pilot_report(records)
    group = ("buyer", 4, "structured", 3)
    assert report["accurate"][group] == 8
    assert report["full"][group] == 7
    assert report["eligible"]
