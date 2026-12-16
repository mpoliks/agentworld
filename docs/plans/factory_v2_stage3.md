# Factory V2 stage 3 — pre-registration: joint building, treatment or noise?

**Status: launch request, 2026-12-16. Confirmatory.** Test plan item F3
([test plan](test_plan.md)). Drafted by the GPU operator's agent for the planner to
review. Once merged, the commit that merges it is the pre-registration: the design, outcome,
test and decision rule below may not change after launch.

## Question

Stage 2 ([findings](factory_v2_stage2.md)) found that new output gets used almost only
in runs where agents pool inputs into **joint builds**. That regime appeared after the
cutoff on:

- 5/8 seeds with scrap + slow rest + eating;
- 2/8 in control;
- 3/8 under the placebo, where eating is allowed but gives no advantage.

Any change to the prompt sends a run down a different path. So we can't tell whether the
combination of rules causes the regime, or whether every arm just draws it at random with
roughly the same probability.

Stage 3 separates the two with more seeds and a new arm that measures resampling noise
directly.

## Design

Everything not listed here is identical to stage 2: same engine, same explicit interface,
same model and sampling, fresh 8-turn warmup per seed, fork before turn 9, closed market
(outside orders and grants withdrawn on V1's taper), horizon turn 51. The runner is the
unchanged stage-2 `run_seed`. `stage3.py` only defines the arms and the request seeds.

| Arm | Rules from turn 9 | Purpose |
| --- | --- | --- |
| `control` | baseline | reference |
| `control-rerun` | baseline | **noise check**: identical rules; model request seeds re-drawn after the fork (`request_seed("<seed>:rerun", round, agent)`). Warmup is shared. |
| `eat-fullrest` | eating allowed (restores up to 6), full rest | **placebo**: a rule notice and a new action, with no energy advantage |
| `scrap-slowrest-eat` | free scrapping, idle restores +2, eating restores up to 6 | **treatment**: the stage-2 combination arm |

- **Seeds:** 201–232 (32 seeds), the first stage-3 block in the test plan.
- **Model:** Gemma 4 12B IT Q4_K_M, llama.cpp b13304, 8 parallel slots, temperature 0.7,
  top_p 0.95 (identical to stages 1–2).
- **Size:** 8 + 4 × 43 = 180 unique rounds per seed, 5,760 rounds in total. At about
  15 s per round that is about 46 min per seed and **about 24.5 h** for the batch.

## Outcomes

**Primary outcome (binary, per seed and arm):** whether any joint build happens in
turns 12–51. This is `joint_builds > 0` in the `post` window, from
`scripts/swarm/factory_v2/metrics2.py`.

**Primary test:** `scrap-slowrest-eat` vs `control`, two-sided Fisher exact test on the
2 × 2 table (arm × regime), α = 0.05. Simulated power with 32 seeds:

- about 0.82 if the true rates are 25% vs 62% (the stage-2 point estimates);
- about 0.46 for 25% vs 50%.

**Checks**, using the same test against `control` (the decision rule uses them; they are
not separate hypotheses):

- `control-rerun` vs `control`: path noise.
- `eat-fullrest` vs `control`: the placebo.

**Secondary outcomes**, reported descriptively as per-seed values, paired median
differences from `control`, and counts of seeds up and down, with no tests:

- `made_then_used`, `tools_built`, `builds_from_post_cut_inputs`
- `peer_sales`, `idle_with_make_feasible`
- `consumed`, `scrapped`, `repeat_pairs`

**Decision rule** (implemented in `scripts/swarm/factory_v2/analyze3.py`, applied in this
order):

1. **NOISE.** `control-rerun` differs from `control` (p < 0.05): resampling alone moves
   the outcome. Redesign the outcome (e.g., require a sustained regime) before F4.
2. **MECHANISM.** The combination differs (p < 0.05) and the placebo does not: the rules
   are the lever. Proceed to F4 (make goods worth using).
3. **PROMPT EFFECT.** The combination and the placebo both differ: the effect comes from
   announcing a rule change, not from what the rule does. Report it, and design an F4
   arm that controls for disclosure.
4. **NULL.** Otherwise. The stage-2 lead does not replicate at this power. Report it, and
   move to F4 with joint building as a secondary outcome only.

## Invariants

- Uses only new modules (`stage3.py`, `analyze3.py`). The stage-2 files pinned in the
  stage-2 manifests are not edited. The manifest's `policy` field records the SHA-256 of
  `stage3.py`.
- One GPU job at a time. A failed seed writes `error.json` and the queue continues. A
  ledger failure, replay divergence or changed study stops the queue.
- No saved model decision is ever regenerated. Interrupted seeds resume by replaying
  saved rounds.
- Results reach `main` through `export.py` (`outputs/factory/stage3-gemma4/`). The
  findings note is written from `analyze3` and `analyze2` output, not hand-copied numbers.

## CPU checks (done before this request)

- `engine/tests/test_factory_v2_stage3.py`:
  - the arm design matches this document;
  - only `control-rerun` re-draws request seeds;
  - the warmup is shared and post-fork seeds differ;
  - scripted fixtures produce identical `control` and `control-rerun` results;
  - the primary outcome is positive for the joint-production fixtures (`compact`,
    `renew`) and zero for `idle` and `stockpiler`;
  - each of the four branches of the decision rule fires on synthetic data.
- `stage3 --controls --seeds 1`: all 8 scripted policies run in 1.3 s. `eater` consumes
  only in the arms that allow eating.

## Launch (GPU operator, after merge)

```bash
# 1. smoke test: 1 seed, control + control-rerun, one round after the fork
.venv/bin/python -u -m scripts.swarm.factory_v2.stage3 --model gemma4 --smoke

# 2. full batch, in tmux
tmux new -d -s agentworld-stage3 "systemd-inhibit --what=sleep:idle --why='Factory V2 stage 3' \
  env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -u -m scripts.swarm.factory_v2.stage3 \
  --model gemma4 --seeds $(seq -s ' ' 201 232); echo STAGE3_EXIT=\$?; exec bash"

# 3. monitor
python3 -m scripts.progress --watch
.venv/bin/python -m scripts.swarm.factory_v2.stage3 --status

# 4. after completion
.venv/bin/python -m scripts.swarm.factory_v2.export stage3-gemma4
.venv/bin/python -m scripts.swarm.factory_v2.analyze3
.venv/bin/python -m scripts.swarm.factory_v2.analyze2 --batch stage3-gemma4
```

Interim looks: the GPU operator may check progress and failures, but `analyze3` is not
run on partial data. Stopping early for efficacy isn't allowed. If the batch has to stop,
report the seeds completed as a truncated sample.
