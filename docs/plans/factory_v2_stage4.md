# Factory V2 stage 4 — exploratory: does eating pay enough to renew production?

**Status: exploratory protocol, 2026-12-17. Not a confirmation.** The stage-3
registration stands. Its result was NULL ([results](factory_v2_stage3_results.md)):
joint building was common in the control and the combination did not raise it.
Joint building is secondary here.

## Question

After outside orders and grants end, do agents keep making goods that they use
in the same late window? Stage 2 and stage 3 allowed eating, but a full rest
restored as much energy as a meal. Agents ate 0–5 units per seed. This batch
changes one payoff. Idle restores 1 energy instead of 6. Eating still restores
up to 6. Solo production stays available. No dividend, spoilage, or new tool rule.

## Design

Same engine, explicit interface, model, and sampling as stage 3. Fresh 8-turn
warmup, fork before turn 9, closed market, horizon turn 51. The runner is
stage 2's `run_seed`. `stage4.py` defines the arms and attaches `renewal`.

| Arm | Rules from turn 9 | Purpose |
| --- | --- | --- |
| `eat-fullrest` | eat restores up to 6; idle still refills | eating-enabled control |
| `eat-fullrest-rerun` | the same rules; request seeds redrawn after the fork | resampling band |
| `eat-beats-rest` | eat restores up to 6; idle restores 1 | the only payoff change |

Both changed arms receive one rule notice. The rerun receives the same notice
as the control. There is no silent arm: turning eating off would make the
count incomparable.

- **Seeds:** 301–308. Batch `stage4-gemma4`. About 137 rounds per seed, about
  35 minutes, about 5 hours for eight seeds.
- **Model:** Gemma 4 12B IT Q4_K_M, the stage-3 settings.

## Outcome

**Screen:** `renewed` in `t32-41` and in `t42-51`, from `metrics4.py`. A good
counts when it is made and consumed for positive energy inside that window.
Carry-over, resale, spoilage, scrap, and unused builds do not count. Own and
peer are reported separately.

**Exploratory rule**, in `analyze4.py`, applied only after all eight seeds
finish. No interim readout and no significance claim:

1. Paired median of `eat-beats-rest` minus `eat-fullrest` is positive in both
   windows.
2. That median is larger than the rerun's paired median in both windows.
3. If either fails, stop this payoff. If both pass, write a separate
   confirmatory protocol. Do not launch it from this result alone.

Report joint builds, made-then-used, consumption, and peer sales from
`analyze2` as description. A joint build is not renewal.

## Scripted acceptance

`stage4 --controls` checks the renewal accounting. `stage4 --screen` checks the
payoff on two policies:

- **hoarder:** make when possible, never eat. Renewal is zero in every arm.
- **metabolic:** make a specialty good. When eating can restore more than idle,
  do not keep a surplus: the engine eats the oldest unit first, and a buffer
  would be used only after it had aged out of the window. Renewal is zero
  under the control and positive in both windows under `eat-beats-rest`. The
  rerun matches the control.

A designed appetite is not an objective the agents invented.

## Launch

```bash
.venv/bin/python -m scripts.swarm.factory_v2.stage4 --controls
.venv/bin/python -m scripts.swarm.factory_v2.stage4 --screen
.venv/bin/python -u -m scripts.swarm.factory_v2.stage4 --model gemma4 --smoke
```

The full batch waits on a smoke test with valid replies, the rule notice, and
a balanced ledger. Then:

```bash
tmux new -d -s agentworld-stage4 "systemd-inhibit --what=sleep:idle --why='Factory V2 stage 4 exploratory' \
  env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -u -m scripts.swarm.factory_v2.stage4 \
  --model gemma4 --seeds $(seq -s ' ' 301 308); echo STAGE4_EXIT=\$?; exec bash"
python3 -m scripts.progress --watch
```

After all eight seeds: export `stage4-gemma4`, run `analyze4`, then `analyze2`.
