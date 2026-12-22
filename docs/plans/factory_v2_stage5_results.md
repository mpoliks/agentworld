# Factory V2 stage 5 — exploratory result: stating the comparison does not renew production

**Status: complete, 2026-12-18. Exploratory answer: not enough.** This is not a
confirmation. Protocol: [factory_v2_stage5.md](factory_v2_stage5.md), commit `e9dfda9`.
Data: `outputs/factory/stage5-gemma4/`. The blocks below are the output of `analyze5`
and `analyze2` on that export.

## Run

- Batch `stage5-gemma4`: seeds 309–316, two arms, 752 unique rounds, 0 failed seeds.
  Ran 2026-12-18 12:08 → 15:29 EST.
- `analyze5.py` was written after the run. It applies the question already fixed in the
  protocol and adds no new rule.
- Raw data archived 2026-12-22 on the Tensorbook, not yet copied off it. SHA-256:
  - `stage5-gemma4.tar.zst`: `ac8a77dab7457fe6bc8ea791629ef39b3050138d5dccf3775d1ed0baa8eca7d0`
  - `stage5-smoke-gemma4.tar.zst`: `3f182ed50cb32c95c4f8d02a21536f373e3cc46484bf94789d1b3e9fe9ec9b85`

## Readout

```
.venv/bin/python -m scripts.swarm.factory_v2.analyze5
seeds: 8 (309-316)  count: renewed

t32-41
  eat-beats-rest     0   0   0   0   0   0   0   0
  eat-stated         0   0   0   0   0   1   0   0   median Δ   0.0  (+1/-0 of 8)

t42-51
  eat-beats-rest     0   0   0   0   0   0   0   0
  eat-stated         0   0   0   0   0   0   0   0   median Δ   0.0  (+0/-0 of 8)

NOT ENOUGH: stating the comparison does not renew production in both windows.
```

The protocol asked whether `eat-stated` has a positive paired median in both windows. It
has one in neither.

## What changed instead

Post-cutoff window (turns 12–51), paired against `eat-beats-rest`. Descriptive only.

| Outcome | Median Δ | Seeds up/down of 8 |
| --- | --- | --- |
| units made | −1 | 3/4 |
| consumed | +0.5 | 4/3 |
| energy from consumption | +8.5 | 5/3 |
| energy from rest | −12 | 1/7 |
| idle turns | −13 | 1/7 |
| idle while a make was feasible | +5 | 7/1 |
| peer sales | −4 | 2/5 |
| joint builds | 0 | 3/2 |

Agents rested less under the stated wording. This batch has no rerun arm, so there is no
resampling band to judge these shifts against, and none is claimed as an effect.

Production did not stop: agents made 26–51 units per seed after the cutoff in both arms.
They ate 0–8 of them.

## Limit on the interpretation

Stages 4 and 5 are described as payoff tests, but two features of the game weaken that
reading:

- The system prompt says "No assigned objective or activity quota"
  (`scripts/swarm/factory_protocol.py`).
- `make` is the only action that spends energy (`scripts/swarm/factory.py`).

A meal therefore only helps an agent that already wants to make more goods. An agent with
no such goal gives up nothing by resting. These stages show that this energy rule does not
renew production, however it is worded. They do not show that the model ignores a payoff
it was asked to pursue.

## Consequence

Do not confirm this payoff, and do not run another wording of it. Before the next Factory
payoff test, decide what makes output worth having, and record it as a designed objective
rather than something the agents invented.
