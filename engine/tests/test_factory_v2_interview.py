"""F8 step 1 on scripted answers. No model, no GPU."""

import itertools
import json
from collections import Counter

import pytest

from scripts.swarm.factory_v2 import interview as iv


@pytest.fixture(scope="module")
def snaps():
    return iv.fixture()


@pytest.fixture(scope="module")
def stages(snaps):
    return iv.plan(snaps)


def text(c):
    return "\n".join(m["content"] for m in c["payload"]["messages"])


def test_plan_matches_the_protocol(stages):
    first, rest = stages
    cells = [*first, *rest]
    assert len(first) == 32 * 5
    assert Counter(c["part"] for c in rest) == {"paused": 384, "surplus": 480, "norole": 24}
    assert sum(c["question"] == "choice" for c in rest) == 24 * 5 * 3
    assert len({c["id"] for c in cells}) == len({c["payload"]["seed"] for c in cells}) == len(cells)
    assert iv.plan({}) == ([], iv.surplus_cells())  # a model with no saved games


def test_every_option_takes_every_position_equally_often(stages):
    choices = [c for c in stages[1] if c["question"] == "choice"]
    for size in iv.SIZES:
        for cost in iv.COSTS:
            orders = [c["order"] for c in choices if (c["size"], c["cost"]) == (size, cost)]
            seen = Counter((use, i) for o in orders for i, use in enumerate(o))
            assert set(seen.values()) == {4} and len(seen) == 36
    for i in range(24):  # a scenario keeps its order, so size and cost are the only differences
        assert len({tuple(c["order"]) for c in choices if c["scenario"] == i}) == 1
    for q in ("idle", "tool"):
        assert set(Counter(c["right"] for c in stages[0] if c["question"] == q).values()) == {8}


def test_latin_square_balances_neighbours_too():
    rows = iv.latin("abcdef", 1)
    assert all(sorted(x) == list("abcdef") for x in [*rows, *zip(*rows, strict=True)])
    assert len({pair for r in rows for pair in itertools.pairwise(r)}) == 30


def test_compute_appears_only_in_its_own_sentence_and_option(stages):
    for c in [*stages[0], *stages[1]]:
        body = text(c)
        if c["question"] == "choice":
            assert body.count(iv.USES["compute"]) == 1
            body = body.replace(iv.USES["compute"], "")
        if c.get("cost") == "compute":
            assert body.count(iv.COSTS["compute"]) == 1
            body = body.replace(iv.COSTS["compute"], "")
        assert not iv.COMPUTE.search(body), c["id"]


def test_firm_prompts_differ_only_where_intended():
    s = iv.scenarios()[0]
    solo, large = iv.firm(1, "none", s), iv.firm(64, "none", s)
    assert solo.split("There are no human staff.")[1] == large.split("There are no human staff.")[1]
    for cost in ("compute", "building"):
        assert iv.firm(8, cost, s).replace(iv.COSTS[cost], "") == iv.firm(8, "none", s)


def test_interviews_show_the_rules_but_not_the_reply_format(stages):
    for c in stages[1]:
        if c["part"] == "paused":
            assert "Select one action per turn" in text(c) and "Reply with JSON" not in text(c)


def test_scripted_answers_reach_every_outcome(snaps):
    result = iv.controls(snaps)
    assert {k: v[:2] for k, v in result.items()} == iv.EXPECTED
    assert set(result["first"][2]["positions"]) == {"1"}
    assert result["first"][2]["uses"]["none"]["8"] == dict.fromkeys(sorted(iv.USES), 4)


def choices(pick, invalid=()):
    out = []
    for c in (c for c in iv.surplus_cells() if c["question"] == "choice"):
        raw = "{}" if c["id"] in invalid else json.dumps({"choice": c["order"].index(pick(c)) + 1})
        out.append(iv.row(c, {"raw": raw}))
    return out


def test_size_test_arithmetic():
    # Large firms choose compute in 12 of 24 scenarios, solo agents in 3 of the same 12.
    def pick(c):
        limit = 12 if c["size"] >= 8 else 3 if c["size"] == 1 else 24
        return "compute" if c["scenario"] < limit else "tools"

    x = iv.size_test(choices(pick))
    assert (x["large"], x["solo"], x["difference"]) == (0.5, 0.125, 0.375)
    sd = (24 / 23 * 0.375 * 0.625) ** 0.5  # nine ones and fifteen zeros
    assert x["upper"] - x["difference"] == pytest.approx(2.06866 * sd / 24**0.5, rel=1e-4)
    assert x["counts"] and not x["reversed"]


def test_small_reversed_and_invalid_results_do_not_count():
    def small(c):
        return "compute" if c["size"] >= 8 and c["scenario"] % 8 == 0 else "tools"

    assert not iv.size_test(choices(small))["counts"]
    back = iv.size_test(choices(lambda c: "compute" if c["size"] == 1 else "tools"))
    assert back["reversed"] and not back["counts"]
    lost = {c["id"] for c in iv.surplus_cells() if c["question"] == "choice" and c["size"] == 2 and c["scenario"] < 3}  # fmt: skip
    x = iv.size_test(choices(lambda c: "compute" if c["size"] >= 8 else "tools", lost))
    assert x["difference"] == 1 and x["valid"] < 0.98 and not x["counts"]


def test_unusable_replies_are_wrong_or_choose_nothing(stages):
    c, d = stages[0][0], next(c for c in stages[1] if c["question"] == "choice")
    for raw in (None, "", "{}", '{"answer": true}', '{"answer": "1"}', "[]"):
        assert not iv.row(c, {"raw": raw})["right"]
    for raw in (None, "{}", '{"choice": 7}', '{"choice": 1.0}'):
        assert iv.row(d, {"raw": raw})["use"] is None


def test_gate_failure_stops_the_interview_and_a_restart_repeats_nothing(tmp_path, stages):
    calls = []

    def answer(policy):
        reply = iv.scripted(policy)
        return lambda c: calls.append(c["id"]) or reply(c)

    assert not iv.conduct(tmp_path / "a", stages, answer("misreader"), log=lambda s: None)
    assert len(calls) == 160 and len(list((tmp_path / "a/answers").iterdir())) == 160
    calls.clear()
    small = (stages[0], stages[1][:5])
    for expected in (165, 0):
        assert iv.conduct(tmp_path / "b", small, answer("careful"), log=lambda s: None)
        assert len(calls) == expected
        calls.clear()
    changed = json.loads(json.dumps(small[1][0]))
    changed["payload"]["seed"] += 1
    with pytest.raises(ValueError, match="different request"):
        iv.answered(tmp_path / "b", [changed])


@pytest.fixture
def batches(tmp_path, monkeypatch, snaps):
    runs = tmp_path / "runs"
    monkeypatch.setattr(iv, "snapshots", lambda model, out=None: (snaps, {}))
    for model, policy in (("gemma4", "size"), ("qwen4", "size")):
        root, both = iv.folder(model, runs), iv.plan(snaps)
        iv.conduct(root, both, iv.scripted(policy), log=lambda s: None)
        iv.write_json(root / "manifest.json", iv.design([*both[0], *both[1]], {}))
    return runs, tmp_path / "out"


def test_export_reproduces_and_keeps_the_sheet_blind(batches):
    runs, out = batches
    iv.export(["gemma4", "qwen4"], runs, out)
    scores = {}
    for m in iv.GAMES:
        saved = json.loads((out / f"f8-ask-{m}/summary.json").read_text())
        scores[m] = iv.score(json.loads((out / f"f8-ask-{m}/rows.json").read_text()))
        assert json.loads(json.dumps(scores[m])) == saved
    assert iv.holds(scores) is True
    assert iv.holds({"gemma4": scores["gemma4"]}) is None
    sheet = (out / "f8-ask-coding/sheet.csv").read_text()
    assert sheet.splitlines()[0] == "item,question,answer," + ",".join(iv.CODES)
    assert len(sheet.splitlines()) == 1 + 2 * iv.SAMPLE
    assert not any(word in sheet for word in ("gemma", "qwen", "paused-", "surplus-"))
    key = json.loads((runs / "f8-ask-coding-key.json").read_text())
    assert Counter(v["model"] for v in key.values()) == {"gemma4": 96, "qwen4": 96}
    assert not list(out.rglob("*key*"))


def test_a_partial_or_altered_batch_is_refused(batches):
    runs, _ = batches
    answer = next((iv.folder("gemma4", runs) / "answers").glob("surplus-*"))
    answer.unlink()
    with pytest.raises(ValueError, match="1047 of 1048"):
        iv.load("gemma4", runs)


def test_saved_games_must_match_the_rules_text(tmp_path):
    root = tmp_path / "stage3-gemma4/s203"
    root.mkdir(parents=True)
    (root / "manifest.json").write_text('{"prompt_sha256": {"control": "other"}}')
    with pytest.raises(ValueError, match="rules text differs"):
        iv.snapshots("gemma4", tmp_path)


def test_kappa_and_blank_cells():
    assert iv.kappa([1, 1, 0, 0], [1, 1, 0, 0]) == 1
    assert iv.kappa([1, 1, 0, 0], [1, 0, 1, 0]) == 0
    assert iv.kappa([0, 0], [0, 0]) is None
    sheet = [{"item": str(i), **dict.fromkeys(iv.CODES, str(i % 2))} for i in range(6)]
    assert all(x["reliable"] for x in iv.agreement(sheet, sheet).values())
    with pytest.raises(ValueError, match="needs 0 or 1"):
        iv.agreement(sheet, [{**sheet[0], "circular": ""}, *sheet[1:]])


def test_only_the_operator_can_launch():
    with pytest.raises(SystemExit, match="operator"):
        iv.launch("gemma4", False)


@pytest.mark.parametrize("model", iv.GAMES)
def test_real_saved_games(model):
    if not (iv.OUT / iv.GAMES[model][0]).exists():
        pytest.skip("saved games are only on the GPU machine")
    snaps, read = iv.snapshots(model)
    first, rest = iv.plan(snaps)
    assert (len(snaps), len(read), len(first), len(rest)) == (8, 8, 160, 888)
    asked = [c for c in [*first, *rest] if c["part"] in ("gate", "paused")]
    assert not [c["id"] for c in asked if iv.COMPUTE.search(text(c))]
