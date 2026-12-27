# Agentworld long-horizon test plan

**Status: drafted 2026-12-16 · owner: both collaborators · review every two
weeks.** This is the shared source of truth for what runs next, in what order,
on which machine, and what counts as a result. Change it through a pull request
whenever you add, reorder or drop an item, so that both of us see the change.

**2026-12-17 update:** Factory V2 [stage 1](factory_v2_stage1.md) and
[stage 2](factory_v2_stage2.md) are complete. [Stage 3](factory_v2_stage3.md)
is running under its original registration. The changes below concern reporting
and future designs only. The targeted suite passes; two numerical failures
remain open in the full Tensorbook suite (H3).

**2026-12-22 update:** Stages 3–5, F5 (Granite) and M1 are complete. Results are linked
from the tracker (§6). No GPU batch is queued.

**2026-12-24 update: hosted models, and nobody waits for a review.** Agent studies now run on hosted models through OpenRouter ([findings and setup](firm_findings.md)), so either collaborator can launch them. For these studies, this
replaces the GPU handoff and the review rule in §1:

- **Merge your own pull request** when its tests pass. Reviews are welcome and can come afterwards.
- **Still required:** the plan is merged before the first paid study game, and is not changed after results are seen. Exploratory work is labelled so.
- **Each run has one owner, its own block of histories, its own folder and its own spending stop.** Publish scores in `outputs/`, never keys. Transcripts may be published there too, once scanned for keys and private details.
- **Finished modules are not edited while a study that uses them is running.** Add a new module instead.
- **Ask first** only for renting a GPU, spending past a plan's stop, or changing a fixed plan.

Market histories used by the firm economies: 1 to 3 (exploratory), 101 to 118 and 199 (staff test), 203 to 244 (its repeat). **Reserved for Roberto's own firm studies: 1000 to 1999.**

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

Aim to keep one approved launch request queued. If none is approved, prepare
CPU controls; a place in §4 is not permission to start a GPU batch.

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
  201–299 (stage 3), 301–399 (stage 4), 401–499 (cross-model; 401–438 used),
  601–699 (F8), 901–999 (ability; 901–908 used).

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
- **Decision and handoff:** the [merged registration](factory_v2_stage3.md)
  governs, including all secondary outcomes. No interim analysis. Verify the
  committed export's checksums, seeds 201–232 and four arms before running
  `analyze3` and `analyze2`. Report signed rate differences: the test is
  two-sided, so `analyze3`'s word “beats” need not mean an increase.
  Apply the registered decision in order:
  1. **Noise:** if the rerun differs from control, redesign the outcome before F4.
  2. **Mechanism:** if only the combination differs, proceed to F4.
  3. **Prompt effect:** if both combination and placebo differ, control for
     disclosure in F4.
  4. **Null:** otherwise proceed with joint building as a secondary outcome only.
- After the decision, show treatment-only vs control-only seeds and builds in
  both `t32-41` and `t42-51` as exploratory diagnostics, never a new decision rule.

**F4. Does production renew itself after outside demand ends?** Weeks 5–8,
about 40 GPU-hours. The first slice is exploratory, specified in
[factory_v2_stage4.md](factory_v2_stage4.md): seeds 301–308, about 5 GPU-hours.
`eat-fullrest` is the eating-enabled control, `eat-fullrest-rerun` is the
resampling band, and `eat-beats-rest` is the only payoff change (idle restores
1 instead of 6). Confirmation, if the exploratory rule says advance, uses new
seeds inside 309–399 and a separate protocol.

- In stage 2's `slowrest-eat` arm, agents ate only 1–10 units per seed.
  Raise the payoff instead of adding rules.
- Candidate arms:
  - tools cut make energy enough that a tool pays back within its lifetime;
  - eating restores more than resting does;
  - spoilage after 16 or 24 turns, so goods must be used before they expire
    rather than always expiring unused;
  - durable final goods that pay a small per-turn dividend while held.
- Compare one payoff change at a time against matched closed controls. Keep a
  disposal-only control to isolate free storage. Treat dividends as an external
  subsidy check, not evidence of self-financing. Keep solo production available.
- **Proposed renewal screen:** for each window (turns 32–41 and 42–51), count
  distinct goods both made and consumed for positive energy within that window.
  Report carry-over use separately. Split own production from peer supply.
  `made_then_used` alone includes build inputs and later use. Compare against
  an eating-enabled control; no-eating arms are diagnostics, not zero scores.
- **Decision to advance:** require a positive paired median gain over that
  control in both windows. Report resources spent, rest displaced, stock and
  energy changes, and gains/losses by agent. Trace inputs to rule out drawing
  down inherited stock or relying on outside credits. If none qualify, report
  that. Passing shows repeated use, not net welfare or market demand.
- **CPU acceptance before launch:** `metrics4.py` and `stage4.py` are the new
  modules. Resale loops, spoilage, unused builds, and inherited inventory
  alone score zero. A replenishing solo fixture passes without trade. A pooled
  fixture traces fresh inputs to a tool, then to output consumed for positive
  energy. Counts are reported for `t32-41` and `t42-51`. A joint build alone
  establishes neither a firm nor new demand. Apply the [Factory accounting
  rules](factory_v2.md). A designed appetite is not an agent-invented objective.

```bash
.venv/bin/python -m scripts.swarm.factory_v2.stage4 --controls
```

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
- Test persistence across multiple replacement cycles. Fork matched histories
  into no interruption, supplier withdrawal and equivalent service under a new
  operator. Compare lost deliveries, rebuilding cost and recovery time. A
  changed partner list alone is not persistent dependence.

### R — Independent model replications (CPU design first; no GPU allocation)

Inputs for review: Roberto's [Cycles 1–7 briefing][brief], [C8 accounts][c8]
and [handover][handover] at `astra/testing` revision `a938501`. These are
scripted studies in separate economies, not Factory results or evidence of
model preferences. C9 and C10 are proposals. Prepare cases in this order:

1. **C7 — who pays?** Elicit a binding budget choice before revealing position,
   after revealing it and after announcing the transition rule. Vary realized
   mobility separately. Compare fresh contexts with retained histories, votes
   with the analytical break-even rule, and forecasts with individual net gains.
   Equal mean gains can hide different losers.
2. **C5C — can the swarm deliver?** Hold menus, slots and deadlines fixed.
   Compare private nominations, shared capacity disclosure, then the same
   disclosure plus messageboard negotiation. Check the [exact matching bound][c5c]
   against enumeration and an arrival-order script. Report individual access,
   maximum simultaneous reservations, actual reservations and on-time deliveries
   separately. Test both congested and slack cases. A promise is not output.
   For a bargaining claim, separately vary initial rights and transaction costs
   at identical information. Compare net surplus to an enumerated optimum;
   matching the maximum headcount alone does not establish efficiency.
3. **C3 — is a provider necessary?** Use the F6 withdrawal controls with
   explicit route upkeep costs and a hidden interruption date. Count the full
   maintenance bill and test recovery, not just the initial shortfall.
4. **C8 — who captures the surplus?** Swap buyer and seller margins at fixed
   physical output and total surplus. Compare incumbent protection, service
   guarantees and purchase. Blind role labels; check seller consent separately
   from buyer approval. Payments redistribute value; count real costs once.

For each, the planner supplies a separate protocol, scripted reference cases
and settlement tests before requesting a comprehension pilot. Match information
costs and token budgets. Freeze cases, model and prompt hashes, sampling,
invalid-action handling, outcomes and fresh seeds before confirmation. Size
from pilot dispersion across paired economies, not agents, dates or completions.
Use separate batch names and seed blocks outside §1's Factory reservations.
Require another open model family before generalizing. No R study replaces F3–F5.

[brief]: https://github.com/mpoliks/agentworld/blob/a9385018c354fdd337862cfd66f1566ec9dc821d/docs/research/marek_cycles1_7.md
[c5c]: https://github.com/mpoliks/agentworld/blob/a9385018c354fdd337862cfd66f1566ec9dc821d/docs/plans/cycle5c_results.md
[c8]: https://github.com/mpoliks/agentworld/blob/a9385018c354fdd337862cfd66f1566ec9dc821d/docs/plans/cycle8_results.md
[handover]: https://github.com/mpoliks/agentworld/blob/a9385018c354fdd337862cfd66f1566ec9dc821d/docs/research/HANDOVER.md

### E — Simulation engines (P1–P2, CPU)

| ID | Task | Weeks |
| --- | --- | --- |
| E1 | Extend the historical anchor beyond `equilibrium_drift`: hold out years, add a second series (e.g., intermediation share of services GDP), and report RMSE per scenario family | 2–5 |
| E2 | Run Sobol over the flag-gated mechanisms (norms, registration, labor, mission economy) at N = 2048, and report which ones move EBI and welfare | 3–6 |
| E3 | Rerun the adversarial search with replicate seeds and a welfare-loss constraint, and document the counter-example region in `docs/scenarios/adversarial.md` | 4–6 |
| E4 | **Bridge to agent markets:** fit the α-engine's folding and demand-feedback parameters to Factory V2 observables (subcontracting and joint-build rates, resale share, idling), and compare against the stipulated defaults | 8–12 |

For E3, reproduce the comparator at the same revision and hold exposure
fixed before attributing changes to productivity ([CPU briefing][brief]).
For E4, check stability across held-out economies first. Do not fit demand
feedback to gross trades or a binary joint-build outcome alone. Require
separate observations of replenishment and terminal use from F4; report
parameters that the data cannot distinguish instead of assigning point values.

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
| 2–4 | **F3 confirmatory** (32 seeds) | F4 scripted controls, R case design, E1 | U3 |
| 5–8 | F4 exploratory after F3 decision; confirm only if qualified | E2, E3 | U1 |
| 6–10 | F5 cross-model | F3 and F4 findings notes | U4 |
| 9–12 | F6 scale | E4 bridge | dashboard release |

Review points: end of week 4 (the F3 decision), week 8 (advance or stop F4)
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
  engine/tests/test_{local_pilot,swarm,factory,factory_v2,factory_v2_stage2,factory_v2_stage3,factory_v2_stage4,factory_v2_stage5,factory_v2_gate,factory_v2_pilot,factory_v2_interview,factory_v2_interview2,factory_v2_interview3,factory_export,progress,rng_isolation,productive_folding}.py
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
| H1 | Marek (export), Collaborator (analysis from summaries) | done 2026-12-16 | `outputs/factory/` | | `export.py`; `analyze2` reads the export |
| H2 | Marek | done 2026-12-16 | `pyproject.toml` `[tensorbook]` | | full suite: 319 passed, 2 known numerical failures (H3) |
| H3 | Collaborator | investigating on Roberto's branch | `ws/H3-replay`, `ws/H3-exposure` | | [Comparator and exposure][brief]; thresholds unchanged |
| H4 | Marek | partial | | | Archived on the Tensorbook with checksums: Stages 1–2 on 2026-12-16; Stages 3–5, F5 and M1 on 2026-12-22, restore-tested. Still to do: archive the 2026-12-22 model checks, and copy everything to shared storage |
| H5 | Collaborator | not started | | | |
| H6 | Collaborator | ready for review | `ws/H6-agent-instructions` | | Not merged |
| H6 Permission | Roberto | proposed | `ws/H6-permission` | pending | [One-site choice pilot](h6_permission.md) |
| H6 Orders audit | Roberto | offline | `ws/H6-orders-audit` | 756840b | [Scope](h6_orders_audit.md) and [findings](h6_orders_findings.md) |
| H6 Buyer welfare | Roberto | scripted replication | `ws/H6-buyer-welfare` | 756840b | [Plan](h6_buyer_welfare.md) and [results](h6_buyer_findings.md) |
| H6 Adaptive bids | Roberto | scripted | `ws/H6-adaptive-bids` | 756840b | [Plan](h6_adaptive_bids.md) and [results](h6_adaptive_findings.md) |
| H6 Venue learning | Roberto | scripted | `ws/H6-venue-learning` | 756840b | [Plan](h6_venue.md) and [results](h6_venue_findings.md) |
| H6 Exposure | Roberto | scripted | `ws/H6-exposure` | 756840b | [Plan](h6_exposure.md) and [results](h6_exposure_findings.md) |
| H6 Hiring memory | Roberto | scripted | `ws/H6-hiring-memory` | 756840b | [Plan](h6_hiring_memory.md) and [results](h6_hiring_memory_findings.md) |
| H6 Hiring turnover | Roberto | scripted | `ws/H6-hiring-turnover` | 756840b | [Plan](h6_turnover.md) and [results](h6_turnover_findings.md) |
| H6 Commercial records | Roberto | scripted | `ws/H6-commercial-records` | 756840b | [Plan](h6_records.md) and [results](h6_records_findings.md) |
| F3 | Collaborator (review); Marek (runs) | done 2026-12-17 (ran 11:54 Dec 16 → 13:24 Dec 17 EST); **NULL**: combination 18/32 vs control 21/32, p = 0.61; placebo 11/32, p = 0.024 (outside the rule) | `stage3-gemma4` | `653dbd3` ([PR #1](https://github.com/mpoliks/agentworld/pull/1); merged by Marek without planner review) | [pre-registration](factory_v2_stage3.md); [results](factory_v2_stage3_results.md) |
| F4 | Collaborator (design, code); Marek (runs) | done 2026-12-17 21:17 EST; **STOP** | `stage4-gemma4` | `1f81647` | [Result](factory_v2_stage4_results.md). Renewal median Δ 0. Do not confirm this payoff |
| F4-stated | Marek | done 2026-12-18 15:29 EST; exploratory, **not enough** | `stage5-gemma4` | `e9dfda9` | [Probe](factory_v2_stage5.md); [result](factory_v2_stage5_results.md). Renewal median Δ 0 in both windows |
| R | Collaborator (design); Marek (review) | proposed, no GPU allocation | `ws/F4-reproduction-plan` | | C7 → C5C → C3 → C8; [source brief][brief] |
| F5 | Marek | Granite done 2026-12-21 18:30 EST; **NULL, uninformative**: 0/32 joint builds in every arm, about 97% of actions rejected | `stage3-granite42` | `653dbd3` | [Result](factory_v2_f5_results.md). Does not count as a second model family. [Model checks](factory_v2_model_checks.md) 2026-12-22, exploratory: Qwen4 usable, Ministral unresolved |
| F6 | Collaborator (design, code); Marek (runs) | not started | | | |
| F8 | Marek | step 1 registered 2026-12-22 without planner review (Marek's decision); the registered firm-size test does **not hold**; both models pass the rules check on the rewrite and the 1b interviews are done; open answers await two coders; steps 2 and 3 are drafts | `f8-ask-gemma4`, `f8-ask-qwen4`, `f8-ask2-*`, `f8-ask3-*`, `f8-wording-*`, `f8-ask4-*` | the merge of `ws/F8-purpose` | [Protocol](factory_v2_purpose.md), [results so far](factory_v2_purpose_results.md): what do agents say production is for, and do they want compute? Step 1 is about 1 GPU-hour |
| E1 | Collaborator | not started | | | |
| E2 | Collaborator | not started | | | |
| E3 | Collaborator | exploratory sensitivity complete; new search pending | `ws/E3-productivity` | | [CPU briefing][brief] |
| E4 | Collaborator | blocked on stable observables; demand fit needs F4 | | | |
| U1 | Collaborator | blocked on H1 | | | |
| M1 | Collaborator (design); Marek (runs) | done 2026-12-21 21:35 EST; **full claim not supported** | `m1-gemma4-cuda-study` | `a4ef8b1` | [Protocol](m1_margin_swap.md), [result](m1_results.md), [operator handoff](m1_operator.md). Follows printed earnings; does not calculate them in one shot |
| M1 corrected | Collaborator (design); Marek (runs) | **stopped at the comprehension gate** 2026-12-22: 86/96 margins right, every miss in the narrative seller cells; no decisions asked | `ws/M1-corrected-results` | `289d286` | [Calculation repeat and comprehension gate](m1_corrected.md). Blocks 175001–175008 used. M1B held |
| M1 corrected 2 | Marek | done 2026-12-22, decision rule not met; run without planner review (Marek's decision) | `ws/M1-corrected2` | the merge of `ws/M1-corrected2` | [Results](m1_corrected2_results.md), [plan](m1_corrected2.md). Blocks 177000–177104 and 178001–178096 |
| Model screen | Marek | run 2026-12-22 without planner review (Marek's decision): Gemma and Qwen4 pass, Ministral, Granite and Olmo fail (Olmo with a corrected chat template) | `ws/model-screen` | the merge of `ws/model-screen` | [Which models can play](factory_v2_screen.md). Game seeds 701–703 |
| Model screen with reasoning | Marek | finished 2026-12-23: gpt-oss, Gemma and Qwen4 all pass | `ws/gpt-oss` | the merge of `ws/gpt-oss` | [Plan](factory_v2_screen.md#with-reasoning) |
| Ability 1: reasoning off and on | Marek | finished 2026-12-23: prices pass with reasoning on, rules improve but do not pass | `ws/ability-reasoning` | the merge of `ws/ability-reasoning` | [Plan and results](ability_reasoning.md). Blocks 179000–179024 |
| Ability 2: closed market, reasoning off and on | Marek | done 2026-12-23, no planner review (Marek's decision): Qwen4 used fewer goods with reasoning on, 1.4 against 9.4 (p = 0.016); gpt-oss kept trading | `ws/ability-market` | the merge of `ws/ability-market` | [Plan and results](ability_market.md). Seeds 901–908 |
| Factory baselines | Marek | done 2026-12-23, exploratory, CPU only: random play keeps production going; stage 3 Gemma does not beat it | `ws/baselines` | the merge of `ws/baselines` | [Design and results](factory_v2_baselines.md). Seeds 2001–2200; 201–232 for comparison |
| Definitions of random | Marek | done 2026-12-23, exploratory, CPU only: production continues under all ten; Gemma scores about the same as its own mix of moves with random details | `ws/random-sensitivity` | the merge of `ws/random-sensitivity` | [Design and results](factory_v2_random.md). Seeds 2001–2200; 201–232 for comparison |
| Firm takeover | Marek | proposal 2026-12-23, not built or registered | `ws/firm-takeover` | the merge of `ws/firm-takeover` | [Proposal](firm_takeover.md): an agent takes over one firm in a scripted supply chain; control and a profit share are varied separately |
| Six scripted firms | Marek | done 2026-12-23: version 1 failed one mark, version 2 passed all; no AI model | `ws/firm-scripts` | the merge of `ws/firm-scripts` | [Plan and results](firm_scripts.md). Histories 861001–861200, 862001–862200; tuning 860001–860060 |
| Firm pilot: an AI buyer takes over | Marek | fixed 2026-12-23 without planner review (Marek's decision); gpt-oss at low failed the understanding check, second check fixed | `ws/firm-pilot` | the merge of `ws/firm-pilot` | [Plan](firm_pilot.md). Practice 863001–863005, histories 864001–864020 |
| U2 | Marek | not started | | | |
| U3 | Collaborator | not started | | | |
| U4 | Collaborator | not started | | | |
