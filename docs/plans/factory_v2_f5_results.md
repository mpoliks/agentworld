# F5 — Stage 3 on Granite 4.2 8B: NULL, and uninformative about joint building

**Status: complete, 2026-12-21. Registered decision: NULL.** Test plan item F5.
Design: the frozen [stage 3 registration](factory_v2_stage3.md) (`653dbd3`), with only the
model and seeds changed. Data: `outputs/factory/stage3-granite42/`. Reported separately
from Gemma and not pooled.

## Run

- Batch `stage3-granite42`: Granite 4.2 8B Q4_K_M, seeds 401–432, four arms, 5,760 unique
  rounds, 0 failed seeds. Ran 2026-12-21 10:30 → 18:30 EST, about 5 s per round.
- `v2/stage3.py` has the same hash as in the Gemma batch (`8dbdcc40…18d4`).
- `analyze3` was first run after all 32 seeds had finished.
- Raw data archived 2026-12-22 on the Tensorbook, not yet copied off it. SHA-256:
  - `stage3-granite42.tar.zst`: `54a8754983a4e1c5abfc8cf8022a455fe0fe2767357a377fa1a4112ec2297de2`
  - `stage3-smoke-granite42.tar.zst`: `f66933ca28edb777720ac0ca53a6db3fda11b8c60759d8ac63b409fe2bd057fc`

## Registered result

```
.venv/bin/python -m scripts.swarm.factory_v2.analyze3 --batch stage3-granite42
seeds: 32 (401-432)  window: post  outcome: joint_builds > 0
  scrap-slowrest-eat    0/32  vs control  0/32  Fisher p = 1.0000  (primary)
  control-rerun         0/32  vs control  0/32  Fisher p = 1.0000  (check)
  eat-fullrest          0/32  vs control  0/32  Fisher p = 1.0000  (check)
NULL: no detectable difference at the pre-registered alpha.
```

No Granite seed produced a joint build in any arm. No arm built a tool, ate or scrapped a
unit either.

## Why this is not a replication

Granite barely took part in the market. This check is descriptive and was added after the
run. It is not part of the registered rule.

```bash
.venv/bin/python -m scripts.swarm.factory_v2.engagement stage3-gemma4 stage3-granite42
```

Turns 12–51, 10,240 agent-turns per arm:

| Arm | Gemma rejected | Granite rejected | Gemma units made | Granite units made | Granite seeds producing |
| --- | --- | --- | --- | --- | --- |
| `control` | 15.0% | 96.9% | 1,415 | 6 | 3/32 |
| `control-rerun` | 11.5% | 97.8% | 1,384 | 1 | 1/32 |
| `eat-fullrest` | 12.6% | 96.5% | 1,305 | 2 | 1/32 |
| `scrap-slowrest-eat` | 9.5% | 96.5% | 1,558 | 12 | 6/32 |

In Granite's control arm the most common rejection was `missing_input` (5,036 of 9,920),
then `invalid_offer` (3,132) and `nothing_to_cancel` (1,517). It attempted to make a good
on 7 of 10,240 turns.

This did not begin at the cutoff. In the raw warmup rounds, which are not in the export,
Granite made 2 units in 2,048 agent-turns. Gemma made 914 over the same number.

Joint building needs goods. With almost none made, the outcome is at its floor in every
arm and could not have detected a difference. F5 is therefore evidence neither for nor
against Gemma's Stage 3 null. It does show that basic engagement with this game does not
carry over to Granite under the same prompt and settings. It does not show why: capability,
the prompt format and disabled reasoning were not separated.

## The smoke test missed it

The smoke test checked for valid replies and found no errors. Every action at its one
post-warmup turn was rejected: 8/8 in `control` and 8/8 in `control-rerun`. A valid reply
is not a playable policy.

## Consequence

- The rule that a result must appear in at least two model families is still unmet. F5
  should not count as the second family.
- Before another model runs, add an engagement gate to the smoke test: a maximum rejection
  rate and a minimum number of units made in warmup. Fix both thresholds before launch.
- Run that smoke test on Ministral 3 14B before giving it a full batch.
