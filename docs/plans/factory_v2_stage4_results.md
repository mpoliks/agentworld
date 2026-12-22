# Factory V2 stage 4 — exploratory result: the energy payoff does not renew production

**Status: complete, 2026-12-17. Exploratory decision: STOP.** This is not a
confirmation. Protocol: [factory_v2_stage4.md](factory_v2_stage4.md), commit
`1f81647`. Data: `outputs/factory/stage4-gemma4/`. The blocks below are the
output of `analyze4` and `analyze2` on that export.

## Run

- Batch `stage4-gemma4`: seeds 301–308, three arms, 1,096 unique rounds, 0
  failed seeds. Ran 2026-12-17 16:35 → 21:17 EST, about 15 s per round.
- Smoke batch `stage4-smoke-gemma4` completed 10 rounds with both rule notices
  and no ledger error. It is not part of the eight-seed result.
- The scripted screen, run before launch, renewed 32 goods in each late window
  under `eat-beats-rest` and zero under `eat-fullrest`. That is a CPU policy,
  not model evidence.
- Raw data archived 2026-12-22 on the Tensorbook, not yet copied off it. SHA-256:
  - `stage4-gemma4.tar.zst`: `f0d5714642a81a8319e79d21c64d733ed22ccb38d343d6152eec97ca31746679`
  - `stage4-smoke-gemma4.tar.zst`: `0c67d0bf572f363e8901b3ee47baff47ec602aeace15c4d33b1888918aeb22ab`

## Decision

```
.venv/bin/python -m scripts.swarm.factory_v2.analyze4 --batch stage4-gemma4
seeds: 8 (301-308)  count: renewed

t32-41
  eat-fullrest            0    0    0    0    0    0    1    0
  eat-fullrest-rerun      0    0    0    0    0    0    0    0   median Δ    0.0  (+0/-1 of 8)
  eat-beats-rest          0    0    0    0    0    0    0    0   median Δ    0.0  (+0/-1 of 8)

t42-51
  eat-fullrest            0    0    0    0    0    0    0    0
  eat-fullrest-rerun      0    0    0    0    0    0    0    0   median Δ    0.0  (+0/-0 of 8)
  eat-beats-rest          0    0    0    0    0    0    0    0   median Δ    0.0  (+0/-0 of 8)

STOP: the payoff does not clear the eating-enabled control by more than resampling.
```

Goods made and consumed for positive energy inside the same late window stay
at zero under the payoff. One control seed renews one good in the first
window. The resampling arm does not move the count. Stop this payoff. Do not
write a confirmation from it.

## What the model did instead

Post-cutoff window, paired against `eat-fullrest`. Full rest does not log a
rest event, so its rest energy is zero by accounting. The payoff logs every
point restored by idling.

```
.venv/bin/python -m scripts.swarm.factory_v2.analyze2 --batch stage4-gemma4 \
    --control eat-fullrest --metrics units_made consumed energy_from_consumption \
    energy_from_rest peer_sales joint_builds idle_with_make_feasible
```

| Outcome | `eat-fullrest-rerun` | `eat-beats-rest` |
| --- | --- | --- |
| units made | −1.5 (4/4) | 0 (3/3) |
| consumed | +0.5 (4/2) | −0.5 (3/4) |
| energy from consumption | +1 (4/3) | +2.5 (5/2) |
| energy from rest | 0 | +91.5 (8/0) |
| peer sales | +2 (5/2) | −10.5 (1/7) |
| joint builds | 0 (1/3) | +2 (4/2) |
| idle while make was feasible | +5.5 (5/3) | +18.5 (7/0) |

Consumption stays in the same 0–6 units seen in earlier stages. The extra
energy comes from many small rests. Agents also idle more often while a make
is feasible, and peer sales fall by more than the rerun moves them. Joint
building remains a secondary count and is within a few builds of the control.
None of these descriptions reverses the renewal stop.

## Consequence

The payoff is available: a scripted agent that spends surplus stock renews
production in both windows. Gemma 4, given the same rules and one notice,
covers the energy gap by resting. Another rest penalty is not the next
Factory batch. The open question is whether this model follows a disclosed
payoff at all. That is M1, which keeps physical flows fixed and scores one
decision against a known earnings table.
