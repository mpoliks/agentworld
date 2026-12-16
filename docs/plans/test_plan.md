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

| Role | Responsibility |
| --- | --- |
| **GPU operator** | Owns the Tensorbook queue. Launches, monitors and resumes agent-market batches. One GPU job at a time. |
| **Analyst / engine lead** | Owns CPU engine work, analysis scripts, dashboard, and findings-note review. |

Assign names to roles in the tracker table (§6), not in code. Either person can
hold both roles for a workstream; the point is that each workstream has exactly
one owner.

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

- **Commit summaries, not raw rounds.** After each batch, copy each seed's
  `summary.json` and the batch `plan.json` to `outputs/factory/<batch>/` and
  commit them. They total about 50–70 KB per seed. The analysis scripts must be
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

Plan for about 60 GPU-hours a week if the machine runs overnight and over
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
| 1–2 | idle or F3 smoke test | H1–H5 | U2 |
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
  engine/tests/test_{local_pilot,swarm,factory,factory_v2,factory_v2_stage2,progress,rng_isolation,productive_folding}.py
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
| H1 | | not started | | | |
| H2 | | not started | | | |
| H3 | | not started | | | |
| H4 | | not started | | | |
| H5 | | not started | | | |
| F3 | | not started | `stage3-gemma4` | | needs `control-rerun` arm |
| F4 | | not started | | | |
| F5 | | not started | | | |
| F6 | | not started | | | |
| E1 | | not started | | | |
| E2 | | not started | | | |
| E3 | | not started | | | |
| E4 | | blocked on F3 | | | |
| U1 | | blocked on H1 | | | |
| U2 | | not started | | | |
| U3 | | not started | | | |
| U4 | | not started | | | |
