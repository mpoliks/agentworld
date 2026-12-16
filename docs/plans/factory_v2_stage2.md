# Factory V2 stage 2 — do uses and losses for goods sustain production?

**2026-12-16 · batch `stage2-gemma4` · seeds 101–108 · complete, 0 failures.**
Gemma 4 12B IT Q4_K_M via local llama.cpp on the Tensorbook. 8 seeds × (8 warmup
rounds + 7 arms × 43 rounds) = 2,472 rounds, about 1h20m per seed
(17:54 → 04:55 EST).

## Design

Each seed runs a fresh 8-turn warmup under the explicit interface (stage 1),
storage 6 and baseline rules. It forks before turn 9, with a `state_digest` check
that every arm starts from the same state. External orders and grants are
withdrawn in every arm (`closed`), and the horizon is extended to turn 51. Each
rule change is disclosed once as a notice. There are no recommendations and no
rewards for activity.

| arm | rule from turn 9 |
|---|---|
| control | none |
| scrap | free voluntary destruction of a held unit |
| spoil8 | each unit is destroyed 8 turns after creation, wherever it is (stock, offer, charter pledge) |
| slowrest | idling restores +2 energy instead of a full refill |
| slowrest-eat | slow rest, plus `consume` (eat a held unit) restores up to 6 |
| eat-fullrest | `consume` available but rest still refills fully — the **placebo** |
| scrap-slowrest-eat | all three |

The windows below are post-cut turns 12–51 unless stated. "Δ" is the median of
per-seed differences from the same seed's control. "+a/−b" counts the seeds above
and below control. With 8 seeds, a uniform 8/0 split has two-sided sign-test
p ≈ 0.008, and 7/1 has p ≈ 0.07.

Reproduce:

```bash
.venv/bin/python -m scripts.swarm.factory_v2.analyze2 --batch stage2-gemma4 --window post
```

## Findings

### 1. The large, uniform effects are mechanical

- **spoil8 destroys output and stops building.**
  - Units made rose by 67 (8/0), and about 100 units spoiled per seed.
  - Made-then-used fell to 0 on every seed, as did tools built (−11, 0/8).
  - Storage saturation vanished: fraction full fell by 0.34 (0/8).
  - Idling while a make was feasible rose by 40 (8/0).
  - Agents kept producing into a sink. Spoilage relieves saturation by
    destroying goods, not by giving them a use.
- **scrap frees space but induces idling.**
  - Units scrapped rose by 12.5 (7/0), and fraction full fell by 0.12 (1/7).
  - Units made rose by 17.5 (8/0).
  - Idling while a make was feasible also rose by 16.5 (8/0).
  - Rejections fell by 24.5 (0/8), and invalid offers fell by 13.5 (1/7).
- **Eating is used, but sparingly.**
  - slowrest-eat consumed units on all 8 seeds, but only 1–10 per seed, for 2–26 energy.
  - Agents met almost all of their energy needs by resting: about 89 energy from
    rest against about 10 from consumption.
- **The placebo works.** In eat-fullrest, eating gives no advantage, and it was
  rarely used: 0–4 units, consumption on 4 of 8 seeds.
- **Slow rest raises idling.**
  - Idling rose by 16–20 (8/0).
  - Idling while a make was feasible did not rise (slowrest +0.5, 4/4).
  - The extra idling is energy-forced resting, not disengagement.

### 2. Use of new output is bimodal: a joint-build regime appears or it doesn't

Made-then-used counts are lumpy. Seed-arm runs either sit near 0–10, or reach
25–85 when agents settle into **joint builds** (pooled-input tools). The share of
seeds where any joint build happened after the cut:

| arm | seeds with joint builds | median made_then_used | median Δ (+/−) |
|---|---|---|---|
| control | 2/8 | 5 | — |
| scrap | 3/8 | 7 | +3.5 (5/2) |
| spoil8 | 0/8 | 0 | −5 (0/8) |
| slowrest | 1/8 | 6 | +1.5 (4/4) |
| slowrest-eat | 3/8 | 8 | +5.5 (6/2) |
| eat-fullrest (placebo) | 3/8 | 11 | +2.5 (4/3) |
| scrap-slowrest-eat | **5/8** | 26.5 | **+19 (5/3)** |

The combination arm has the highest rate of the joint-build regime and the most
builds from post-cut inputs (+9.5, 5/1). It is also the only arm still using new
output in the last window, turns 42–51 (+5, 5/0). However, **the placebo moves
the same measures by a comparable amount** (3/8 seeds with joint builds; tooled
units +2.5, 6/2). With 8 seeds, 5/8 against 2/8 is not distinguishable from the
path divergence that any prompt change causes. This is a lead, not a result.

### 3. Peer trade falls where goods gain a private use

- Peer sales fell under slowrest-eat (−10, 2/6) and scrap-slowrest-eat (−11.5, 1/7).
- They fell less under scrap (−3, 2/6) and spoil8 (−6, 2/6).
- They were unchanged under the placebo (+1, 4/4) and slowrest (−0.5).

When a unit can be eaten or pooled into a joint build, agents seem to sell less.
This may be substitution away from trade, not new demand.

### 4. No arm restarts outside demand

Human sales were 0 everywhere, as designed. Repeat partner pairs appear only
alongside joint builds: control has them on 2/8 seeds, and scrap-slowrest-eat has
them on 5/8 (+1, 4/0), the same lead with the same placebo caveat. No arm sustains
trade growth beyond control.

## Caveats

- **Path divergence noise.** Any prompt difference forks the trajectory. The
  placebo shows that this alone shifts measures that depend on the joint-build
  regime by roughly as much as the real treatments do. Only effects with
  near-uniform signs (8/0, 7/1) should be read as treatment effects.
- **One model, one quantisation, one market size** (8 agents, storage 6).
- **Measures are model-reported actions,** checked by the engine ledger. No
  ledger failures occurred, and the runner re-raises balance errors.
- **Slow rest and eating changed energy accounting.** The idle counts include
  forced rest, so use `idle_with_make_feasible` for disengagement.

## What next

1. **Settle the combination arm's joint-build lead with more seeds.** Run 16+
   seeds of control, placebo and scrap-slowrest-eat only. That is about 35 min per
   seed at 3 arms (137 rounds at about 15 s), so 16 seeds take about 9.5 h. Pre-register "joint builds after the
   cut > 0" as the primary binary outcome.
2. **Raise the value of eating instead of adding rules.** For example, make
   tools reduce make energy enough that eating pays. Eating is now a marginal
   energy source, so its effect on demand cannot show.
3. **Drop spoilage at 8 turns** as a demand mechanism. It is a pure sink at this
   horizon. A longer lifetime (16–24 turns) might reach the regime where goods
   must be used before they expire, rather than one where they always expire
   unused.
