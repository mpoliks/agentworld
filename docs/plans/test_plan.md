# Agentworld long-horizon test plan

**Status: drafted 2026-12-16 · owner: both collaborators · review every two
weeks.** This is the shared source of truth for what runs next, in what order,
on which machine, and what counts as a result. Change it through a pull request
whenever you add, reorder or drop an item, so that both of us see the change.

Current state: Factory V2 stages 1 and 2 are complete
([stage 1](factory_v2_stage1.md), [stage 2](factory_v2_stage2.md)). The engines
have committed validation results (see the [README](../../README.md)). The
targeted suite passes. The full suite has two known numerical failures plus
missing-dependency failures on the Tensorbook.

---

## 1. Working in sync

### Roles

| Role | Who | Works from | Responsibility |
| --- | --- | --- | --- |
| **GPU operator** | Marek | The Tensorbook (only machine with the GPU and `.agentworld/` data) | Reviews launch requests, runs smoke tests and batches, monitors and resumes them, archives raw rounds, commits summaries |
| **Planner** | Collaborator | A fresh clone, CPU only, with frontier foundation models for planning, code and analysis | Writes study designs, implements arms and metrics, runs CPU tests and scripted controls, analyses committed summaries, drafts findings notes |

Each workstream has exactly one owner, recorded in the tracker (§6). The
planner cannot run GPU batches and cannot see `.agentworld/`. Anything they
need from a run must reach `main` as a committed summary (§1, "Sharing
results").

### Planner ↔ GPU handoff

The GPU is the scarce resource. Planning runs ahead of it, so the queue never
sits idle.

1. **Launch request (planner).** Open a pull request containing:
   - the study design in `docs/plans/<study>.md`;
   - the code, as new modules only;
   - tests and scripted-control output that pass on CPU;
   - the exact launch command, batch name, seeds and expected runtime from §2.

   For example:
   `.venv/bin/python -m scripts.swarm.factory_v2.<stage> --controls --seeds 1`
   must succeed and show that every new metric moves in the expected direction
   for the scripted policies.
2. **Review (GPU operator).** Check the invariants (§5), run the CPU tests on the
   Tensorbook, merge, then run a 1-seed GPU smoke test. Post the smoke summary
   (valid replies, notices shown, ledger balanced) on the pull request.
3. **Run (GPU operator).** Launch in tmux `agentworld-<batch>` and post the ETA.
   If a seed fails, post its `error.json` on the pull request. Never patch a
   running batch.
4. **Return (GPU operator).** Commit the summaries to `outputs/factory/<batch>/`,
   archive the raw rounds, and post completion.
5. **Analyse (planner).** Generate tables from the committed summaries and draft
   the findings note. The GPU operator reviews the note against the raw rounds
   when a claim depends on individual events.

Keep **at least one approved launch request queued** behind the running batch.
When the queue is empty, the GPU operator runs the next exploratory item in §4.

### Working with frontier-model agents

Much of the planning and code will be drafted by frontier models. To keep that
safe and reproducible:

- **Repo-level instructions.** `AGENTS.md` (with `CLAUDE.md` pointing to it)
  states the invariants in §5, the seed blocks, the batch naming rules and the
  test command. Every agent session reads it first (task H6).
- **Plans are specs.** Each workstream item names its files, its inputs and
  outputs, and an acceptance check that a model can run on CPU.
- **Write code, not results.** Models write code and analysis scripts. Every
  number in a findings note comes from a script run on committed data, never
  from a model's paraphrase.
- **Same rules for model-drafted pull requests.** They get the same review as
  hand-written ones. The GPU operator checks especially for edits to pinned
  files and to completed batch directories.
- **Agents never launch GPU jobs** and never write under `.agentworld/runs/`.

### Branches and reviews

- `main` is always green on the targeted suite (§5). No direct commits to `main`
  except plan and status edits.
- One branch per workstream, named `ws/<id>-<slug>` (e.g. `ws/F3-confirmatory`).
- Open a pull request per workstream. The other collaborator reviews it.
- Findings notes go through review before anyone cites them.

### Pre-registration

Before launching any confirmatory batch:

1. Commit the design to `docs/plans/<study>.md`: arms, seeds, horizon, primary
   outcome, test, decision rule.
2. Merge that commit to `main`. The batch's `manifest.json` pins source hashes,
   so the plan commit and the code commit must both precede launch.
3. Record the plan commit hash in the tracker (§6).

Exploratory batches don't need this, but must be labelled exploratory in their
findings note.

### Sharing results

`.agentworld/` is gitignored and lives only on the Tensorbook. To keep both
collaborators on the same evidence:

- **Commit summaries, not raw rounds.** After each batch, run
  `.venv/bin/python -m scripts.swarm.factory_v2.export <batch>`, which copies
  each seed's `summary.json` and `manifest.json` and the batch `plan.json` to
  `outputs/factory/<batch>/` with checksums, then commit them. They total about 50–70 KB per seed. The analysis scripts must be
  able to run from these summaries alone.
- **Archive raw rounds off-repo.** Tar each finished batch
  (`<batch>.tar.zst`, about 10 MB per seed) and put it in shared storage. Record
  the SHA-256 in the batch's findings note.
- **Never edit or overwrite a completed batch.** Re-analysis writes to a new
  path. New runs use a new batch name.

### Naming

- Batches: `<stage>-<model>[-<variant>]`, e.g. `stage3-gemma4`,
  `stage3-granite42`.
- Seeds: each stage gets a fresh block of seeds, so no seed is ever reused
  across stages. Used so far: 1–3 (stage 1), 101–108 (stage 2). Reserved:
  201–299 (stage 3), 301–399 (stage 4), 401–499 (cross-model).

### Monitoring

Anyone on the machine runs `python3 -m scripts.progress --watch`. Batches run in a
tmux session named `agentworld-<batch>`. The GPU operator posts launch, ETA and
completion in the shared channel, and records each in the tracker.

---

## 2. Compute budget

Measured on the Tensorbook (RTX 3080 Ti Laptop, 16 GB): Gemma 4 12B Q4_K_M,
8 parallel slots. A round of 8 agents takes about **15 s**. More slots don't
help, because the GPU is saturated at 8.

| Design | Rounds per seed | Time per seed | 32 seeds |
| --- | --- | --- | --- |
| 8 warmup turns + 3 arms × 43 turns | 137 | ≈ 35 min | ≈ 18.5 h |
| 8 warmup turns + 4 arms × 43 turns | 180 | ≈ 46 min | ≈ 24.5 h |
| 8 warmup turns + 7 arms × 43 turns (stage 2) | 309 | ≈ 78 min | ≈ 42 h |

Only the GPU operator's machine runs batches. Plan for about 60 GPU-hours a week if the machine runs overnight and over
weekends. CPU engine work runs anywhere, in parallel with the GPU queue.

---

## 3. Workstreams

Priorities: **P0** blocks trustworthy results; **P1** is the main line of
evidence; **P2** extends it; **P3** is UX and presentation.

### H — Hygiene and reproducibility (P0, weeks 1–2)

| ID | Task | Done when |
| --- | --- | --- |
| H1 | Commit stage 1 and stage 2 summaries to `outputs/factory/`. Make `analyze2` read them, so analysis works without `.agentworld/`. | The collaborator reproduces the stage-2 tables from a fresh clone |
| H2 | Install pandas, pyarrow and SALib in the Tensorbook venv, or pin a `[tensorbook]` extra | Full suite imports everywhere |
| H3 | Diagnose `test_convergence_pinned[baroque_cathedral]` and the adversarial counter-example reproduction under NumPy 2.4 vs the pinned versions | Each is fixed, re-pinned with a documented reason, or marked `xfail` with an issue |
| H4 | Archive stage 1 and 2 raw rounds off-repo with checksums | Hashes recorded in the findings notes |
| H5 | CI: a GitHub Action running the targeted suite and ruff on changed files | Green badge on `main` |
| H6 | `AGENTS.md` at the repo root (with `CLAUDE.md` pointing to it): invariants, seed blocks, batch naming, test command, handoff steps | A fresh agent session follows the rules without being told |

### F — Agent-market experiments (P1, GPU)

**F3. Stage 3 confirmatory: is joint building a treatment effect or path noise?**
Weeks 2–4, about 25 GPU-hours.

- Stage 2 found a candidate effect. Joint builds after the cutoff appeared on
  5/8 seeds with scrap + slow rest + eating, against 2/8 in control. But the
  placebo reached 3/8, and any prompt change sends a run down a different path.
- **Arms (4):**
  - `control`
  - `control-rerun`: identical rules, with request seeds re-drawn after the
    fork, to measure pure path-divergence noise
  - `eat-fullrest`: the placebo
  - `scrap-slowrest-eat`
- **Seeds:** 32 (201–232). Horizon 51.
- **Primary outcome:** whether any joint build happens in turns 12–51 (binary,
  per seed and arm).
- **Test:** two-sided Fisher exact test of the combination against control,
  α = 0.05. Simulated power at 32 seeds is about 0.82 for a true effect of
  25% → 62%, and about 0.46 for 25% → 50%.
- **Secondary outcomes,** reported as paired medians with sign counts, not
  tested:
  - made-then-used
  - tools built
  - peer sales
  - idling while a make was feasible
- **Decision rule:**
  - If the combination beats control and the placebo doesn't, mechanisms are
    the lever: go to F4.
  - If `control-rerun` differs from `control` as much as the treatments do,
    the outcome is dominated by noise: redesign the outcome before F4.
- **Code needed:**
  - a `control-rerun` arm (re-drawn request seed after the fork);
  - a new `stage3.py`, so the pinned stage-2 files stay untouched.

**F4. Make goods worth using.** Weeks 5–8, about 40 GPU-hours. Exploratory first
(8 seeds), then a confirmatory follow-up on the best arm.

- Stage 2 showed that eating is a marginal energy source: agents ate only
  1–10 units per seed. Raise the payoff instead of adding rules.
- Candidate arms:
  - tools cut make energy enough that a tool pays back within its lifetime;
  - eating restores more than resting does;
  - spoilage after 16 or 24 turns, so goods must be used before they expire
    rather than always expiring unused;
  - durable final goods that pay a small per-turn dividend while held.
- Calibrate each arm first with scripted policies: rational play should
  strictly prefer use to hoarding.

**F5. Cross-model replication.** Weeks 6–10, about 30 GPU-hours.

- Rerun the F3 design (or the F4 winner) with at least one other open model
  already cached locally: Granite 4.2 8B and Ministral 3 14B. Qwen4 35B-A3B
  needs a RAM check.
- Batch names `stage3-<model>`, seeds 401+.
- Report per model and never pool. A result holds only if it appears in at
  least 2 model families.

**F6. Scale and duration.** Weeks 9–12.

- 16 agents (about 30 s per round) and a 101-turn horizon, for the best
  mechanism only.
- The question: does the joint-build regime persist, spread or decay?

### E — Simulation engines (P1–P2, CPU)

| ID | Task | Weeks |
| --- | --- | --- |
| E1 | Extend the historical anchor beyond `equilibrium_drift`: hold out years, add a second series (e.g., intermediation share of services GDP), and report RMSE per scenario family | 2–5 |
| E2 | Run Sobol over the flag-gated mechanisms (norms, registration, labor, mission economy) at N = 2048, and report which ones move EBI and welfare | 3–6 |
| E3 | Rerun the adversarial search with replicate seeds and a welfare-loss constraint, and document the counter-example region in `docs/scenarios/adversarial.md` | 4–6 |
| E4 | **Bridge to agent markets:** fit the α-engine's folding and demand-feedback parameters to Factory V2 observables (subcontracting and joint-build rates, resale share, idling), and compare against the stipulated defaults | 8–12 |

E4 is where the two research lines meet: it replaces stipulated agent behavior
with observed behavior where possible. Start it only after F3 settles whether
the observables are stable.

### U — Interfaces and UX (P3, ongoing)

| ID | Task | Weeks |
| --- | --- | --- |
| U1 | Add an agent-market section to the dashboard: per-arm paired differences with seed-level dots, built from `outputs/factory/` | 4–7 |
| U2 | Progress monitor: show the stage-3 arm layout, write a one-line status to a file for remote checks, and flag stalls | 2–3 |
| U3 | Findings-note template and an `analyze` command that writes its tables directly, so numbers in notes are never hand-copied | 3–4 |
| U4 | Dashboard copy pass: align §1 wording with `epistemic_status.md`, and mark speculative vs calibrated parameters in the UI | 6–8 |

---

## 4. Timeline at a glance

| Weeks | GPU | CPU / analysis | UX |
| --- | --- | --- | --- |
| 1–2 | F3 smoke test once its request is merged | H1, H6 first, then H2–H5; F3 launch request | U2 |
| 2–4 | **F3 confirmatory** (32 seeds) | E1 | U3 |
| 5–8 | F4 exploratory, then confirmatory | E2, E3 | U1 |
| 6–10 | F5 cross-model | F3 and F4 findings notes | U4 |
| 9–12 | F6 scale | E4 bridge | dashboard release |

Review points: end of week 4 (the F3 decision), week 8 (pick the F4 mechanism)
and week 12 (write-up).

---

## 5. Definition of done for any batch

- Plan committed and, if confirmatory, pre-registered (§1).
- Smoke test on 1 seed passes: valid replies, rule notices shown, ledger balanced.
- `python3 -m scripts.progress` shows every seed as completed, or failures are
  explained.
- Summaries committed to `outputs/factory/<batch>/`, and raw rounds archived
  with checksums.
- The findings note reports per-seed raw values, paired differences and sign
  counts, the primary test if pre-registered, and its caveats. Analysis scripts
  generate the numbers.
- Targeted suite green:

```bash
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q \
  engine/tests/test_{local_pilot,swarm,factory,factory_v2,factory_v2_stage2,factory_v2_stage3,factory_export,progress,rng_isolation,productive_folding}.py
```

### Invariants

- V1 files and completed batch directories are never modified.
- Pinned source files are never edited while a batch that pins them is running.
  New stages get new modules.
- One GPU worker at a time.
- No model decision is regenerated to replace a saved one.

---

## 6. Tracker

Update this table in the same pull request as the work.

| ID | Owner | Status | Branch / batch | Plan commit | Notes |
| --- | --- | --- | --- | --- | --- |
| M1B | Collaborator, Marek | Pilot done 2026-12-22; **failed the accuracy minimum** (55% usable, 80% needed), no study | `ws/M1B-written-steps` | `0f29520` | [Draft](m1b_working_space.md), [amendment](m1b_written_steps.md), [pilot result](m1b_pilot_results.md). Cause found: the [prompt omitted who makes the kits](m1b_wording_results.md); with new wording Gemma and Qwen4 both pass |
| H1 | Marek (export), Collaborator (analysis from summaries) | done 2026-12-16 | `outputs/factory/` | | `export.py`; `analyze2` reads the export |
| H2 | Marek | done 2026-12-16 | `pyproject.toml` `[tensorbook]` | | full suite: 319 passed, 2 known numerical failures (H3) |
| H3 | Collaborator | investigating | `ws/H3-replay`, `ws/H3-exposure` | `0327890` | [Comparator](h3_replay.md), [scale](h3_scale.md), [exposure](cycle2_exposure.md). Thresholds unchanged |
| H4 | Marek | not started | | | |
| H5 | Collaborator | not started | | | |
| H6 | Collaborator | ready for review | `ws/H6-agent-instructions` | | Root instructions and CLAUDE.md link |
| F3 | Collaborator (review); Marek (runs) | running since 2026-12-16 11:54 EST, ETA ~2026-12-17 09:30 | `stage3-gemma4` | `653dbd3` (PR #1; merged by Marek without planner review) | [pre-registration](factory_v2_stage3.md); smoke test passed |
| F4 | Collaborator (design, code); Marek (runs) | not started | | | |
| F5 | Marek | not started | | | |
| F6 | Collaborator (design, code); Marek (runs) | not started | | | |
| E1 | Collaborator | not started | | | |
| E2 | Collaborator | not started | | | |
| E3 | Collaborator | exploratory sensitivity complete, new search pending | `ws/E3-productivity` | `0327890` | [Fixed-point sweep](cycle2_productivity.md) |
| E4 | Collaborator | blocked on F3 | | | |
| U1 | Collaborator | blocked on H1 | | | |
| M1 | Collaborator | CPU validated, awaiting review | `ws/M1-margin-swap` | `1576fe3` | [Independent language-model study](m1_margin_swap.md), [operator handoff](m1_operator.md). Scripted fixtures only. |
| M2 | Collaborator | CPU proposal only, behind M1 | `ws/M2-temporality` | `97117c8` | [Independent C7 first ballots](m2_temporality.md), no GPU request |
| U2 | Marek | not started | | | |
| U3 | Collaborator | not started | | | |
| U4 | Collaborator | not started | | | |
| N1 | Collaborator | internal N1–N3 replication complete, for review | `ws/N1-passive` | `bd3a49a` | [Original diagnostic](cycle2_necessity.md), [passive market](passive_results.md), no model runs |
| N4 | Collaborator | internal holdout complete, for review | `ws/N4-autonomy` | `37bcbfa` | [Autonomy](cycle4_results.md), CPU only |
| N4B | Collaborator | exploratory temporal audit complete | `ws/N4-temporal` | `abfb1ca` | [Methods](temporal_methods.md), [results](temporal_results.md), CPU only |
| N4B futures | Collaborator | exploratory conditional futures complete | `ws/N4-futures` | `31ec12c` | [Future risk](futures_results.md), CPU only |
| C5 | Collaborator | symmetric learning pilot complete | `ws/C5-asymmetry` | `46638a7` | [Design](cycle5_design.md), [pilot](cycle5_pilot.md), CPU only |
| C5B | Collaborator | internal replication and resource screen complete | `ws/C5B-alternatives` | `cceec4d` | [Findings](cycle5b_results.md), [replay](cycle5b_replay.md), CPU only |
| C5C | Collaborator | branch-frozen internal replication and exploratory drills complete | `ws/C5C-collective` | `39346dd` | [Findings](cycle5c_results.md), [briefing](../research/marek_cycle5c.md), CPU only |
| C6 | Collaborator | branch-frozen internal validation and exploratory stress tests complete | `ws/C6-resilience` | `d349c8e` | [Methods](cycle6_results.md), [briefing](../research/marek_cycle6.md), CPU only |
| C7 | Collaborator | branch-frozen mobility study and exact coalition enumeration complete | `ws/C7-solidarity` | `82ed0e4` | [Methods](cycle7_results.md), [briefing](../research/marek_cycle7.md), CPU only |
| C8 | Collaborator | isolated production accounts and branch-frozen histories complete | `ws/C8-interdependence` | `9d89791` | [Methods](cycle8_results.md), [briefing](../research/marek_cycles1_7.md), CPU only |
