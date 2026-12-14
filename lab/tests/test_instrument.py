from agentworld_lab.card import load_card
from agentworld_lab.runner import build_runs, execute, measures


def test_gode_sunder_zi_check(cards_dir):
    card = load_card(cards_dir / "instrument_zi.yaml")
    runs = execute(build_runs(card, seeds=12), {}, 0.0)
    eff = {}
    for r in runs:
        eff.setdefault(r.population.name, []).append(measures(r)["efficiency_mean"])
        assert r.market.ledger.total("cash") == 0
    mean = {k: sum(v) / len(v) for k, v in eff.items()}
    assert mean["zic"] >= 0.90
    assert mean["zic"] > mean["ziu"]


def test_populations_are_paired_by_seed(cards_dir):
    card = load_card(cards_dir / "instrument_zi.yaml")
    runs = build_runs(card, seeds=2)
    by_seed = {}
    for r in runs:
        by_seed.setdefault(r.seed, set()).add(r.spec)
    assert all(len(specs) == 1 for specs in by_seed.values())
