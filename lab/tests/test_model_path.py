import json

import pytest

from agentworld_lab.card import load_card
from agentworld_lab.runlog import export_trace, write_batch
from agentworld_lab.runner import BudgetError, build_runs, execute, make_backend, measures


def _backends(card):
    return {n: make_backend(n, s) for n, s in card.backends.items()}


def test_fake_end_to_end_writes_everything(cards_dir, tmp_path):
    card = load_card(cards_dir / "smoke_fake.yaml")
    runs = build_runs(card, seeds=2)
    backends = _backends(card)
    execute(runs, backends, 0.0)
    assert all(r.status == "complete" for r in runs)
    chat = [r for r in runs if r.population.name == "fake_chat"]
    m = measures(chat[0])
    assert m["model_calls"] > 0 and m["parse_errors"] > 0  # 10% malformed by design
    batch = write_batch(tmp_path / "b", runs, backends, 0.0)
    run_dir = batch / chat[0].run_id
    manifest = json.loads((run_dir / "manifest.json").read_text())
    for k in ("card_digest", "code", "traders", "equilibrium", "policies", "backends", "measures"):
        assert k in manifest
    assert manifest["code"]["prompt_template_digest"]
    trace = json.loads(export_trace(run_dir).read_text())
    assert len(trace["calls"]) == m["model_calls"]
    assert {"events", "trades", "ledger", "decisions", "book"} <= set(trace)


def test_paid_backend_needs_a_cap(cards_dir):
    card = load_card(cards_dir / "smoke_fake.yaml")
    card.backends["chat"].price_per_mtok = (1000.0, 1000.0)
    runs = build_runs(card, ["fake_chat"], 1)
    with pytest.raises(BudgetError):
        execute(runs, _backends(card), 0.0)


def test_cap_stops_spending(cards_dir):
    card = load_card(cards_dir / "smoke_fake.yaml")
    card.backends["chat"].price_per_mtok = (1000.0, 1000.0)
    runs = build_runs(card, ["fake_chat", "zic"], 1)
    execute(runs, _backends(card), 0.5)
    chat = next(r for r in runs if r.population.name == "fake_chat")
    zic = next(r for r in runs if r.population.name == "zic")
    assert chat.status == "budget_exhausted"
    assert zic.status == "complete"  # free runs are unaffected
    assert chat.usd <= 0.5  # the cap is a hard bound
