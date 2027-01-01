# Agentworld

Agentworld is a research repository about economies in which most
participants are AI agents. It asks two linked questions:

1. **Disintermediation or folding?** When agents push transaction costs toward
   zero, do they dissolve intermediaries (the Coasean limit; Coase 1937, 1960;
   Krier 2025), or do they create new layers of priced intermediation whose
   nominal activity outruns real welfare?
2. **Can agent markets sustain production?** When outside human demand and
   income stop, do agents keep producing, trading and investing, or does
   activity collapse?

The repository has two layers of work:

- **Open-physics LLM worlds (`scripts/swarm/native/` — active focus):** Multi-model societies of 50–200 hosted language-model agents living under physical constraints (shared groundwater rivalry, 24-hour intra-day turn clock, free public writings, bare-hands energy cap) with no prescribed economy. Audited and extended in parallel by Roberto Alonso Trillo on [`ws/H6-world-lab`](https://github.com/mpoliks/agentworld/tree/ws/H6-world-lab/docs/world-lab).
- **Parametric simulation engines (`engine/` — v1 baseline):** Stylized α-engine and exo-engine simulators at scale, with empirically anchored noise, global sensitivity analysis and historical validation.

Every claim is conditional on stated assumptions. Read
[`docs/concepts/epistemic_status.md`](docs/concepts/epistemic_status.md) for the
parametric engines, and [`docs/plans/handover.md`](docs/plans/handover.md) +
[`docs/plans/bare_hands.md`](docs/plans/bare_hands.md) for the current LLM-world
study protocol and scope lock.

---

**Newest findings:** [Fifty AI agents, twenty days, no instructions](docs/findings/map-1650.md) — what came about on map 1650, in plain words, with the full history to check it.

**Where the agent economies stand, and what comes next:** [`docs/plans/handover.md`](docs/plans/handover.md) · **Active study spec:** [`docs/plans/bare_hands.md`](docs/plans/bare_hands.md) · **Independent QA & World Lab:** [`ws/H6-world-lab`](https://github.com/mpoliks/agentworld/tree/ws/H6-world-lab/docs/world-lab).

## Repository map

| Path | What it is |
| --- | --- |
| `scripts/swarm/native/` | **Active focus:** open-physics LLM worlds (`anything`, `shared`, `live`, `free_words`, `bare_hands`), institutional scorecard (`institutions_v2.py`), sanitized cost ledger (`cost_ledger.py`), and record exporter (`whole_record.py`) |
| `scripts/swarm/` | Earlier LLM market studies: Swarm V0, Factory V1/V2, hosted firms, `orders`, `valley`, `transition` |
| `outputs/native/whole/` | Committed plain event histories for native worlds |
| `outputs/native/costs/` | Committed sanitized per-run cost & provenance ledgers (`*.cost.json`) |
| `engine/core/`, `engine/scenarios/` | v1 α-engine: vectorized agent economy, 79 registered scenarios (25 on the dashboard) |
| `engine/exo/` | v1 exo-engine: lift / drag / last-mile / differential operators, 11 scenarios |
| `engine/data/empirical_anchors.py` | Calibrated constants, each with source, vintage and scope |
| `engine/validation/` | Historical anchor, prior-predictive sweep, adversarial search |
| `engine/sensitivity.py` | Saltelli/Sobol global sensitivity and the phase-space sweep |
| `scripts/progress.py` | Live terminal monitor for local runs |
| `dashboard/` | Static dashboard (`index.html`) and live run viewer (`live.html`) |
| `docs/findings/` | Findings in plain words, for readers who are new here |
| `docs/plans/` | Active study protocols (`bare_hands.md`, `free_words.md`, `handover.md`) and earlier findings notes |
| `docs/concepts/` | Model documentation and the theory behind each mechanism |
| `docs/bibliography.md` | Sources |

Archived / superseded tracks are preserved as git tags:
- `archive/pre-cleanup-2026-12-16` — retired judge panels, stale scenario atlas, finished plans
- `archive/live-engine-2026-05-23` — Era 2 Three.js 3D spatial sandbox
- `archive/lab-week1-2026-12-14` — double-auction Agentworld Lab prototype
- `archive/astra-testing-2026-12-24` — December operator/benchmark coordination logs

---

## 1. Simulation engines

### α-engine (`engine/`)

A NumPy simulator that represents a large agent population through
importance-weighted prototypes: about 66K per run at small scale, up to tens of
millions at larger scales. It models:

- a **Coasean transaction-cost surface** set by agent capability, protocol
  overhead and enforcement cost;
- a **folding operator**: markets spawn sub-markets when transaction costs fall
  below a threshold and subdivision has positive expected surplus
  (geometric or Hawkes self-exciting kernels);
- **nested governance filters** (law / platform and regulator / individual
  norms), following Krier (2025) and Hadfield (2025, 2026);
- demand feedback, labor, registration regimes and mission-economy levers,
  each behind a feature flag.

Its central diagnostic is the exo-baroque index, **EBI = nominal activity / real
welfare**, reported alongside real welfare per human, Gini and fold depth.

### exo-engine (`engine/exo/`)

A second simulator with a deliberately different ontology, built from Poliks &
Trillo's *Exocapitalism* (2025). It rejects EBI's privileging of last-mile
activity as "real" and models four operators: **lift** (capital's drift through
abstraction layers), **drag** (the labor of producing legibility), **last mile**
(bounded material throughput) and **differential** (market creation from
variance). Where the two engines disagree is itself a result; see
[`docs/concepts/exocapitalism.md`](docs/concepts/exocapitalism.md).

### Uncertainty and calibration

- **Ensembles.** N-seed runs with bootstrapped 5/95 bands, stored as Parquet.
- **Correlated noise.** Student-t marginals (df = 4; Cont 2001) coupled across
  sectors by a copula whose correlations come from BEA 2022 input-output data
  and World Bank regional growth.
- **Network partner sampling.** Scale-free (Atalay et al. 2011) or
  sector-block networks. These are the default for 21 of the 25 dashboard
  scenarios.
- **Global sensitivity.** Saltelli/Sobol first- and total-order indices with
  confidence intervals. The dashboard uses N = 2048. An N = 4096 per-component
  RNG sweep checks that residual indices sit under the noise floor.

### Validation status

These are the committed reference results in `outputs/validation/`:

| Check | Result |
| --- | --- |
| Historical anchor (`equilibrium_drift`, small scale) | RMSE 0.063, bias −0.061, worst year 2009 |
| Prior-predictive sweep (2,000 draws) | P(smooth) 1.85%, P(mixed) 66%, P(baroque) 32%; EBI p05/p50/p95 = 1.58 / 3.18 / 22.3 |
| Adversarial search (1,000 evaluations) | Found a counter-example: EBI > 10 with welfare above the Coasean reference |

The adversarial result means that a high EBI does not by itself imply a welfare
loss. Methods are documented in
[`historical_anchor.md`](docs/concepts/historical_anchor.md),
[`priors.md`](docs/concepts/priors.md) and
[`docs/scenarios/adversarial.md`](docs/scenarios/adversarial.md).

---

## 2. Agent-market experiments

The engines stipulate how agents behave. These experiments observe what language
models actually do when they act as traders. A local Gemma 4 12B model
(llama.cpp, Q4_K_M, temperature 0.7) controls eight agents in a market with
four goods, limited storage and energy, tools that wear out, peer offers, joint
builds and charters. Arms are matched: they share history up to a fork, use
identical request seeds, and are checked by a ledger that conserves goods and
credits. Scripted policies calibrate every metric.

| Study | Design | Main result |
| --- | --- | --- |
| Swarm V0 | 8 agents, 4 conditions, 3 seeds | First-party agents bought more than delegated agents, but income and role were confounded |
| Factory V1 | Outside orders and grants withdrawn after turn 8; 3 seeds | Activity collapsed in the closed market. The cause was mostly accounting: storage filled up (195/240 late turns began full) and nothing ever consumed goods |
| Factory V2 stage 1 | Storage × interface × funding; 3 seeds | A clearer interface relieved saturation and raised peer trade on every seed. More storage led to stockpiling |
| Factory V2 stage 2 | 7 rule arms incl. a placebo; 8 seeds, 51 turns, 2,472 rounds | Spoilage and free scrapping increase waste and idling. Eating is used, but rarely. Joint building is the main route to using new output, and a placebo moves it as much as the treatments do |

**Active line (Dec 29–31, 2026): open-physics hosted worlds (`scripts/swarm/native/`).**
See [`docs/plans/handover.md`](docs/plans/handover.md) for the full progression
from Factory V2 and Firms through `anything`, `shared_ground`, `real_time`,
`free_words`, and the current **`bare_hands`** protocol
([`docs/plans/bare_hands.md`](docs/plans/bare_hands.md)).

```bash
# Launch WORLD LAB (3D Geoscape tactical console: watch live runs, replay, tail 1701-1703, or possess seats):
.venv/bin/python -m scripts.swarm.native.console --port 8777

# Score any committed history on the v2 institutional scorecard:
.venv/bin/python -m scripts.swarm.native.institutions_v2 outputs/native/whole/free-live-shared-1600.json

# Export both plain history and sanitized cost ledger for a finished run:
.venv/bin/python -m scripts.swarm.native.whole_record <run-name>

# Run the native world unit tests (free, no API key):
.venv/bin/python -m pytest -q engine/tests/test_native_*.py
```

Earlier local-GPU and hosted-firm findings notes:
[V1 and the V2 plan](docs/plans/factory_v2.md),
[stage 1](docs/plans/factory_v2_stage1.md),
[stage 2](docs/plans/factory_v2_stage2.md).
Setup and rules: [Tensorbook runbook](docs/tensorbook-pilot.md).

The [long-horizon test plan](docs/plans/test_plan.md) sets the order of work,
pre-registration, result sharing and who runs what. The next experiment adds
more seeds for control, placebo and the combination
arm, with "joint building after the cutoff" as the pre-registered primary
outcome. Read the plan before launching anything; one GPU job runs at a time.

```bash
python3 -m scripts.progress --watch                         # live monitor
.venv/bin/python -m scripts.swarm.factory_v2.stage2 --status
.venv/bin/python -m scripts.swarm.factory_v2.analyze2       # paired results vs control
```

---

## 3. Interfaces

- **Dashboard.** `python engine/build_dashboard.py` writes a self-contained
  `dashboard/index.html` from `outputs/`. It shows scenario trajectories with
  ensemble bands, the phase-space basin map, Sobol indices, and a provenance
  aside for the empirical anchors.
- **Live run viewer.** `agentworld serve --host 127.0.0.1 --port 8765`, then
  open `http://127.0.0.1:8765/`. It streams α, EBI and welfare step by step
  over server-sent events, with a fold-tree view. On a headless machine, tunnel
  it with `ssh -N -L 8765:127.0.0.1:8765 <host>`.
- **Progress monitor.** `python3 -m scripts.progress --watch` shows planned vs
  saved rounds, state, rate and ETA for every local agent-market batch, plus
  the live tmux sessions.

Dashboard text is drafted in `dashboard/copy.md`.

---

## Running

Python 3.10 or newer.

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev,viz,serve]"
python -m pytest engine/tests/          # 317 tests
```

On the Tensorbook, install the tested pins with `pip install -e ".[tensorbook]"`.
Known issues: two numerical tests fail there (NumPy 2.4):
`test_convergence_pinned[baroque_cathedral]` and the adversarial counter-example
reproduction. Both predate the 2026-12 cleanup and are tracked as test-plan item H3.
`test_regression_canonical.py` checks that the canonical scenarios reproduce
`outputs/runs/` to float noise. Treat a failure there as a blocker.

Reproduce the validation results (each takes about a minute at small scale):

```bash
agentworld validate anchor
agentworld validate priors --samples 2000
agentworld validate adversarial --n-evals 1000
```

Other runs:

```bash
agentworld list                                        # α scenarios
agentworld run-all --scale small --workers 4           # ~2-4 min, ~3 GB
agentworld run-all --scale medium --workers 4          # ~30-60 min, ~8 GB
agentworld ensemble-all --seeds 32 --workers 4
agentworld sobol --samples 2048                        # ~30-60 min
agentworld exo run-all && agentworld exo sobol --samples 128
```

The validation results run at small scale on purpose: a 4 GB, 4-core machine
can reproduce every documented number. Larger scales check stability as N
rises.

For local GPU inference (llama.cpp build, model pins, checksums), follow
[`docs/tensorbook-pilot.md`](docs/tensorbook-pilot.md). The model weights and
all run outputs live under `.agentworld/`, which git ignores.

---

## Sources

- [`docs/bibliography.md`](docs/bibliography.md) groups the full reading list
  by topic: Coase, Hayek, Ostrom and Krier on bargaining; Hadfield on
  regulatory markets and normative infrastructure; Tomašev et al. (2025) on
  virtual agent economies; Deleuze and Guattari on the smooth and the
  striated; Poliks & Trillo on exocapitalism.
- [`engine/data/empirical_anchors.py`](engine/data/empirical_anchors.py) gives
  the source, vintage and scope of every calibrated constant.
- [`docs/concepts/`](docs/concepts/) documents each mechanism and the
  argument behind it. Start with `smooth_striated.md`, `coasean_bargaining.md`,
  `fractal_folding.md` and `matryoshkan_alignment.md`.

## Citing

Built from April 2026 by Marek Poliks, in conversation with Benjamin Bratton's
*Agentworld* brief (Antikythera). Its closest neighbours are Krier, *Coasean
Bargaining at Scale* (2025), and Tomašev et al., *Virtual Agent Economy*
(2025). MIT licensed.
