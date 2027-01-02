"""Offline checks on public history and synthetic event fragments. No world execution."""

import hashlib
import json
from pathlib import Path

import pytest

from scripts.swarm.native import open_world_audit as ow


def give(a, b, units, hour=3, what="energy", **kw):
    return {
        "day": 1,
        "hour": hour,
        "kind": "give",
        "by": a,
        "to": b,
        "what": what,
        "units": units,
        **kw,
    }


def test_gross_capital_no_mix_no_value_imputation():
    log = [
        {"kind": "build", "by": "A", "number": 2, "what": "ore", "units": 300, "day": 1},
        {"kind": "build", "by": "B", "number": 2, "what": "ore", "units": 100, "day": 1},
        give("B", "program 2", 500, what="salt"),
        give("program 2", "A", 200, by_orders=True),
        {"kind": "take", "of": "program 2", "by": "A", "what": "energy", "units": 100, "day": 1},
    ]
    dawns = [
        {"day": 2, "people": {"B": [[0, 0], 0], "A": [[0, 1], 1]}},
        {"day": 3, "people": {"A": [[0, 1], 1]}},
    ]
    m = ow.capital(log, {"A", "B"}, list(ow.flows(log)), dawns)["program 2"]
    assert m["inputs"]["build/ore"]["A"]["share"] == "3/4"
    assert m["inputs"]["stock/salt"]["B"]["share"] == "1"
    assert m["payouts"]["energy"]["gini"] == 0.5
    assert m["payouts"]["energy"]["hhi"] == 1
    assert m["payouts"]["energy"]["allocation"]["A"]["units"] == 300
    assert m["survival"] == 0.5
    assert m["stasis_share_after_contribution"] == 0.333333
    assert ow.concentration([0, 0]) == {"hhi": None, "gini": None}


@pytest.mark.parametrize("kind", ["say", "signal", "wrote", "sign"])
def test_match_once_and_only_after_claim(kind):
    claim = {"kind": kind, "by": "Ada", "day": 1, "hour": 2, "text": "I’ll repay Bo 1.20 energy."}
    log = [
        give("Ada", "Bo", 120),
        claim,
        claim,
        give("Ada", "Bo", 120, 2),
        give("Ada", "Bo", 120, 1, by_orders=True, till=10),
        give("Bo", "Ada", 120),
        give("Ada", "Bo", 121),
        give("Ada", "Bo", 120, 4, by_orders=True),
    ]
    result = ow.commitments(log, {"Ada", "Bo"}, list(ow.flows(log)))
    assert result["rows"][0]["transfer"] == 7
    assert result["rows"][0]["reverse_events"] == [5]
    assert result["rows"][1]["status"] == "no_exact_match"


def test_anonymous_or_untyped_promise_and_book_are_not_matches():
    speech = {"kind": "say", "by": "A", "to": "4 near", "text": "I will pay you 2 coal", "day": 1}
    log = [speech, {**speech, "kind": "book"}, {**speech, "text": "I will repay soon"}]
    assert ow.commitments(log, {"A", "B"}, [])["status"] == {"ambiguous": 1, "unparsed": 1}


def test_clusters_and_incomplete_speech():
    d = {
        "day": 2,
        "people": {p: [[x, 1]] for x, p in enumerate("ABC" + " " * 20 + "DEF") if p != " "},
        "steles": [{"id": 8}],
        "relays": [{"id": 5, "x": 1, "y": 2}],
    }
    log = [
        {"kind": "signal", "day": 1, "to": ["D"], "by": "B", "via": ["program 1"]},
        {"kind": "say", "day": 2, "to": "6 near", "by": "B"},
        {"kind": "read", "by": "D", "number": 8, "hands": ["A"]},
        {"kind": "inspect", "target": "ground", "day": 1, "by": "B", "at": [2, 1]},
        {"kind": "relay", "day": 3, "id": 5},
    ]
    result = ow.contact(log, [d])
    assert result["cross_message_edges"] == result["count_only_messages"] == 1
    assert result["chains"][0]["via"] == ["program 1"]
    assert result["cross_texts"][0]["stele"]
    assert result["first_near"] is None
    relay = ow.relays(log, [d])["5"]
    assert relay["first_ground_survey_in_range"] == 1 and relay["first_fulfilled"] == 3


def test_reactions_and_rupture():
    log = [
        {"kind": "combine", "inputs": ["iron", "coal"], "outcome": "steel", "got": 80},
        {
            "kind": "combine",
            "inputs": ["steel", "ore"],
            "outcome": "x",
            "got": 40,
            "traits": ["edge", "optics"],
            "custom": True,
        },
        {"kind": "combine", "outcome": "nothing", "got": 0},
        {"kind": "refused", "what": "combine"},
        {"kind": "use", "effect": "edge"},
        {"kind": "anomaly", "id": 1, "rupture": True},
        {"kind": "force"},
    ]
    s = ow.synthesis(log)
    assert s["recipes"] == {"custom": 1, "canonical": 1, "recursive": 1}
    assert s["success_rate"] == 0.666667
    assert s["traits"]["edge"]["explicit_use"] == 1
    assert s["force"] == 1 and s["anomaly_events"][0]["rupture"]


def test_institution_events():
    z = "program 2"
    log = [
        {"kind": "co_lock", "number": 2},
        {"kind": "co_lock_transfer", "number": 2},
        {"kind": "sealed_design", "thing": "disk"},
        give("A", "B", 10, what="disk"),
        give("B", "C", 10, what="disk"),
        give("A", z, 90, lost=10),
        give(z, "A", 60, lost=2),
        {"kind": "writing handed", "by": "C", "to": z, "number": 6},
        {"kind": "writing taken", "by": "A", "of": z, "number": 6},
    ]
    s = ow.institutions(log, list(ow.flows(log)), set("ABC"))
    assert len(s["co_locks"]) == 2
    assert s["circulating_sealed"] == {"disk": ["A", "B", "C"]}
    assert s["writing_custody"][-1]["deposit"] == 7
    assert all(r["reciprocal"] for r in s["wire_edges"])


def test_no_book_in_discourse_and_no_tail_padding():
    log = [
        {"day": 1, "kind": "book", "text": "ignored " * 400},
        {"day": 1, "kind": "say", "text": "word " * 399},
        {"day": 11, "kind": "wrote", "text": "word " * 400},
    ]
    early, late = ow.discourse(log, 11)
    assert early["ttr_400"] is None and late["shannon_entropy_400"] == 0


def test_missing_dawn_rejected():
    with pytest.raises(ValueError, match="dawns"):
        ow.audit({"days": 1, "minds": {}, "log": []})


def test_published_audit_is_reproducible():
    root = Path(__file__).resolve().parents[2]
    raw = (root / "outputs/native/whole/open-2101.json").read_bytes()
    score = ow.audit(json.loads(raw))
    score["sha256"] = hashlib.sha256(raw).hexdigest()
    assert score == json.loads((root / "docs/findings/open-2101-daily.json").read_text())
    assert ow.render(score) == (root / "docs/findings/open-2101-audit.md").read_text()
    assert sum(d["person_gifts"] for d in score["daily"]) == 310
    assert score["machines"]["program 15"]["payouts"]["energy"]["hhi"] == 0.983305
    assert score["machines"]["program 19"]["contributors"] == ["Brim"]
