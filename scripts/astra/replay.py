"""Read-only adversarial audit. Run from repo root with python -m scripts.astra.replay."""

import itertools
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from engine.core.world import World
from engine.scenarios import _apply_empirical_topology, coasean_paradise, get_scenario
from engine.validation.adversarial import _build_cfg, _evaluate, _measure_paradise_welfare, _RunSpec

ART = "outputs/validation/adversarial_search.json"


def git(*args):
    return subprocess.check_output(["git", *args])


def historical(ref):
    # Only use known, reviewed project revisions. Never import current code in the child.
    commit = git("rev-parse", ref).decode().strip()
    with tempfile.TemporaryDirectory() as root:
        subprocess.run(
            ["tar", "-xf", "-"], cwd=root, check=True, input=git("archive", commit, "engine")
        )
        command = """from engine.validation.adversarial import _RunSpec, _measure_paradise_welfare
print(_measure_paradise_welfare(_RunSpec(), seed=0))"""
        env = dict(os.environ, PYTHONPATH=root)
        return commit, float(
            subprocess.check_output([sys.executable, "-c", command], cwd=root, env=env)
        )


def measure(cfg):
    w = World.build(cfg)
    w.run(progress=False)
    m = w.metrics.history.steps[-1]
    return [float(m.exo_baroque_index), float(m.real_per_capita_welfare)]


def matched(point, spec):
    """Out-of-search seeds 1..16. Preserve productive levers on the candidate."""
    rows = []
    for seed in range(1, 17):
        for anchored in (False, True):
            ref = coasean_paradise()
            ref.seed, ref.population.seed = seed, seed + 7
            ref.n_steps, ref.pairs_per_step = spec.n_steps, spec.pairs_per_step
            ref.population.n_human_prototypes = spec.n_human_prototypes
            ref.population.n_agent_prototypes = spec.n_agent_prototypes
            cand = _build_cfg(point, seed, spec)
            if anchored:
                for cfg in (ref, cand):
                    _apply_empirical_topology(cfg)
            ebi, welfare = measure(cand)
            ablated = _build_cfg(point, seed, spec)
            if anchored:
                _apply_empirical_topology(ablated)
            ablated.topology.base_variance_absorption = 0
            rows.append([seed, anchored, ebi, welfare, measure(ref)[1], *measure(ablated)])
    result = {}
    for flag in (False, True):
        group = np.array([r[2:] for r in rows if r[1] == flag])
        delta = group[:, 1] - group[:, 2]
        boot = np.random.default_rng(20261216).choice(delta, (20000, len(delta))).mean(axis=1)
        result["anchored" if flag else "plain"] = {
            "off_hits": int(((group[:, 3] > 10) & (group[:, 4] > group[:, 2])).sum()),
            "off_mean_delta": float((group[:, 4] - group[:, 2]).mean()),
            "hits": int(((group[:, 0] > 10) & (delta > 0)).sum()),
            "mean_welfare_delta": float(delta.mean()),
            "ci95": np.quantile(boot, [0.025, 0.975]).tolist(),
        }
    return {
        "columns": ["seed", "anchored", "ebi", "candidate", "paradise", "off_ebi", "off_welfare"],
        "rows": rows,
        "summary": result,
    }


def audit():
    saved = json.loads(Path(ART).read_text())
    first = json.loads(git("show", "4ea919d:" + ART))
    spec = _RunSpec()
    registered = get_scenario("baroque_with_high_welfare")
    fields = {
        k: getattr(
            registered.population if k == "agent_capability_mean" else registered.topology, k
        )
        for k in saved["best_point"]
    }
    assert fields == {k: round(v, 4) for k, v in first["best_point"].items()}
    assert fields != saved["best_point"]
    replay = _evaluate(saved["best_point"], spec, saved["seed"])
    np.testing.assert_allclose(replay, [saved["best_ebi"], saved["best_welfare"]], rtol=1e-10)
    history = dict(historical(ref) for ref in ("8b04aae", "464d06d^", "464d06d"))
    current = _measure_paradise_welfare(spec, seed=0)
    np.testing.assert_allclose(
        list(history.values()), [saved["paradise_welfare"]] * 2 + [current], rtol=1e-10
    )
    grid = {}
    for net, noise, fold in itertools.product(
        ("well_mixed", "sbm"), ("gaussian", "t_copula"), ("geometric", "hawkes")
    ):
        cfg = get_scenario("coasean_paradise")
        cfg.seed, cfg.n_steps, cfg.pairs_per_step = 0, spec.n_steps, spec.pairs_per_step
        cfg.population.n_human_prototypes = spec.n_human_prototypes
        cfg.population.n_agent_prototypes = spec.n_agent_prototypes
        cfg.population.network_model = net
        cfg.topology.noise_model, cfg.topology.folding_model = noise, fold
        grid[f"{net}/{noise}/{fold}"] = measure(cfg)[1]
    return {
        "numpy": np.__version__,
        "matched": matched(saved["best_point"], spec),
        "paradise_history": history,
        "paradise_grid": grid,
        "current": current,
        "saved_seed": saved["seed"],
        "saved_replay": replay,
        "original_replay": _evaluate(first["best_point"], spec, first["seed"]),
        "registered_point": fields,
        "registered_seed": registered.seed,
        "registered_population_seed": registered.population.seed,
        "rounded_seed0": _evaluate(fields, spec, 0),
        "registered": measure(registered),
    }


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
