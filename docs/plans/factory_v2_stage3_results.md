# Factory V2 stage 3 — results: joint building is not a treatment effect

**Status: complete, 2026-12-17. Registered decision: NULL.** Test plan item F3.
Registration: [factory_v2_stage3.md](factory_v2_stage3.md), merged as `653dbd3`.
Data: `outputs/factory/stage3-gemma4/`. All numbers below are output from `analyze3` and
`analyze2` on that export, which anyone can re-run from a fresh clone.

## Run

- Batch `stage3-gemma4`: seeds 201–232 × 4 arms, 5,760 unique rounds, 0 failed seeds.
  Ran 2026-12-16 11:54 → 2026-12-17 13:24 EST (about 25.5 h, about 16 s per round).
- Export checked before analysis:
  - 65 files, all SHA-256 values in `index.json` match;
  - 32 seeds (201–232), each with 4 arms.
- Pinned stage-2 files unchanged. V1 run directory untouched.
- Raw data archived 2026-12-22 on the Tensorbook, not yet copied off it. SHA-256:
  - `stage3-gemma4.tar.zst`: `1e2f6dd94e462fb10d68acfb6688a02d238111d00fca23bc381605bbcc6f1228`
  - `stage3-smoke-gemma4.tar.zst`: `c1e43c5e15633002a9e0fbebe1a479d3b6b3cd05c20d00be74561fca6fa6cf11`

## Primary result

```
.venv/bin/python -m scripts.swarm.factory_v2.analyze3
seeds: 32 (201-232)  window: post  outcome: joint_builds > 0
  scrap-slowrest-eat   18/32  vs control 21/32  Fisher p = 0.6088  (primary)
  control-rerun        17/32  vs control 21/32  Fisher p = 0.4455  (check)
  eat-fullrest         11/32  vs control 21/32  Fisher p = 0.0237  (check)
NULL: no detectable difference at the pre-registered alpha.
```

Signed rate differences from control (control rate 66%):

| Arm | Rate | Difference |
| --- | --- | --- |
| `scrap-slowrest-eat` | 56% | −9 points |
| `control-rerun` | 53% | −12 points |
| `eat-fullrest` | 34% | −31 points |

The combination does not raise joint building. Its point estimate is slightly below
control, the opposite direction from stage 2's 5/8 vs 2/8. Under the registered rule
(NOISE → MECHANISM → PROMPT EFFECT → NULL), no branch before NULL fires.

**The placebo result is outside the decision rule.** `eat-fullrest` alone differs from
control (p = 0.024, lower). The registered rule has no branch for "placebo differs,
combination does not", so the verdict stays NULL and this is reported as unplanned.
Three checks were run against one control without a multiplicity correction. Bonferroni
over three gives p ≈ 0.07. The combination, which also announces eating, does not show
the drop. Treat this as a lead for a disclosure arm, not a finding.

## Why the stage-2 lead did not replicate

1. **The control base rate was much higher than planned.** Power was computed for
   25% vs 62%, from stage 2's 2/8 control. Stage 3's control reached 21/32 (66%), so an
   increase of the planned size was not possible. Stage 2's 2/8 was a small-sample low.
2. **Within a seed, the regime is close to a coin flip after the fork.** `control` and
   `control-rerun` share the warmup and the rules. Only the post-fork request seeds differ.
   They agree on the outcome for 18/32 seeds, against 16.3 expected by chance from their
   rates. The other arms agree with control at chance level too:

   | Arm vs control | Both had joint builds | Agree | Control only | Arm only |
   | --- | --- | --- | --- | --- |
   | `control-rerun` | 12 | 18/32 | 9 | 5 |
   | `eat-fullrest` | 8 | 16/32 | 13 | 3 |
   | `scrap-slowrest-eat` | 12 | 17/32 | 9 | 6 |

   The shared 8-turn warmup barely predicts whether a seed enters the regime. Pairing
   seeds across arms therefore buys almost no variance reduction for this outcome.
   NOISE did not fire because the rerun's *rate* matched control, but the per-seed
   outcome is mostly path noise.
3. **The regime builds up late.** Seeds with joint builds, by window:

   | Arm | t12-21 | t22-31 | t32-41 | t42-51 |
   | --- | --- | --- | --- | --- |
   | `control` | 1 | 15 | 17 | 21 |
   | `control-rerun` | 2 | 7 | 11 | 17 |
   | `eat-fullrest` | 3 | 5 | 10 | 11 |
   | `scrap-slowrest-eat` | 3 | 7 | 15 | 17 |

## Exploratory diagnostics (registered in the test plan; not a new decision rule)

These are joint builds in `t32-41` / `t42-51` on seeds where only one of the two arms
entered the regime.

- **Treatment only:** 6 seeds. Treatment builds 4/4, 1/18, 1/0, 13/9, 15/6, 9/7
  (seeds 202, 209, 214, 220, 221, 226). Control is 0/0 on all six.
- **Control only:** 9 seeds. Control builds 12/10, 9/5, 9/5, 8/8, 7/12, 3/4, 5/9, 17/13,
  0/5 (seeds 203, 205, 207, 211, 213, 216, 225, 227, 232). Treatment is 0/0 on all nine.

When a seed enters the regime it usually stays there through both late windows, in
either arm. Which arm gets it varies from seed to seed.

## Secondary outcomes (descriptive; paired median Δ vs control, seeds up/down of 32)

| Outcome | `control-rerun` | `eat-fullrest` | `scrap-slowrest-eat` |
| --- | --- | --- | --- |
| units made | −0.5 (15/16) | −3 (12/19) | +5 (20/11) |
| made then used | −4.5 (11/20) | −3.5 (10/21) | 0 (16/16) |
| tools built | −4 (11/18) | −4.5 (9/23) | −4.5 (11/18) |
| peer sales | +5.5 (21/9) | +9 (24/7) | +4.5 (19/11) |
| builds from post-cut inputs | −2.5 (10/19) | −2 (8/19) | 0 (15/13) |
| consumed | 0 | +2 (25/0) | +1 (28/0) |
| scrapped | 0 | 0 | +12 (32/0) |

- Eating is used on almost every seed where it is allowed, but in token amounts: 0–5
  units per seed, as in stage 2.
- Scrapping is used on every seed, with a median of 12 units.
- The control-rerun column shows how far resampling alone moves these outcomes:
  - made-then-used and tools built move by about as much as under any treatment;
  - peer sales also shift by +5.5.

  So none of the secondary differences is larger than path noise.

## Consequences for F4 (per the registered NULL branch)

- Proceed to F4 with joint building as a **secondary outcome only**.
- Size F4 from noise measured here, not from stage-2 point estimates:
  - the control rate of joint building is about 50–66%;
  - per-seed agreement across a fork is near chance.
- Include a rerun arm, or equivalent resampling, in any F4 confirmation. Without one,
  arm differences on 8 exploratory seeds cannot be told apart from path noise.
- The placebo drop is unplanned. If F4 announces rule changes, consider an arm that
  controls for disclosure.
