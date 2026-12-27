# Orders stress audit at adc2dbc

Scripted simulations — no LLM decisions. Exploratory audit requested in [#44](https://github.com/mpoliks/agentworld/issues/44#issuecomment-8127231827). Do not run hosted stages, inspect sealed games, or change study sources. The three requested upstream checks were run before these additional tests. A floating-point boundary and quiz concern were already [reported](https://github.com/mpoliks/agentworld/issues/44#issuecomment-8129560419).

Test the inherited wage analytically under successful full service, idle rounds and extra words. Compare the buyer's return from retaining versus ending at both prices and both fixed initial wages. Keep starts matched with one incumbent, as in the revised study. Benchmark the built-in choices against a buyer varying recipient count, exact price breakpoints and a minimum margin for sending a named offer. Allow one or two recipients and broadcast for each named job, and vary the secondary job when keeping the incumbent. Keep upstream helpers and only current buyer information. Tune separately for each side and price on 1120100–1120139 and compare on untouched 1121000–1121399. Report paired 95% t intervals on buyer coin per round. The search does not bound arbitrary strategies.

Probe the classification table at exact thresholds and distinguish the share of work from survival of individual agreements. Use synthetic shares and separately use only engine-played controls. No model outcomes or changes to registered thresholds.

## Results

Upstream adc2dbc5751c90741297c9f3e2415754a9c441c5. **The payoff reversal survived. The categorical interpretation needs care before study games.** This is an offline audit on a separate branch. No model was queried. The quiz check used fabricated answer keys, with no pilot replies or blind sheets.

### One numerical error and two interpretation traps

1. Eighteen identical synthetic shares of 0.95 and 0.80 produce a difference of 0.1499999999999999. The one-sided sign-flip probability is 1/262144. The table calls for fewer, but kind returns stay. Reversing the inputs returns stay instead of more. At 0.60 and 0.45 it returns unclear. Apply an agreed precision to all inclusive and exclusive comparisons together, or use exact fractions from integer paid work. Keep the 15-point rule unchanged.
2. With the engine itself on 1120010–1120027 we mixed the existing orders and jobs scripts by history, without changing payoffs or scores. All examples below clear the work and missing-data gates. These are deliberately constructed examples, not estimates of prevalence.
3. The last row uses the existing ahead script. It ends the incumbent deal and hires a round ahead each time. The score tracks prior delegation even though zero late work is under the inherited contract. That distinction is deliberate in the design. Display the original-deal share next to the verdict.

| Mean dear → cheap share | One-sided p for a fall | Current label | What the jobs show |
|---|---:|---|---|
| 100% → 50% | 0.001953 | cheap words end them | All late work still uses the original deal in 9/18 cheap games |
| 44.44% → 0% | 0.003906 | fewer, and do not end them | No cheap game has any late work under a prior deal |
| 22.22% → 0% | 0.0625 | the handover itself ends them | Both means are low, with no independent handover intervention |
| 100% → 100% | 1 | they last at either price | No original deal contributes late work |

These labels follow the stated table. Use quantitative descriptions such as “share at least halves from a base of at least 50%”, “other supported fall”, “both shares low” and “both high and close”. Show zero separately. This preserves the decision rule while avoiding claims of literal disappearance, continuity or handover causality.

### Quiz before spending

The old wording is supposed to detect the known misunderstanding. quiz.tell accepts perfect responses on both pages. live.quizzed checks the current buyer page and the wrong list, which contains only current-page failures. This leaves the old-page sensitivity check to a person. Specify and record that decision explicitly before relying on a pass. A perfect quiz on both pages would leave sensitivity unresolved.

The item about paying twice needs “first time this round to this recipient”. On scripted history 1120000 the same job A offered twice to Moss with the 11-word wish copied into text costs 94 then 72 word units. The first charge is 2 × (25 + 11 + 11), the second 2 × (25 + 11). The automatically supplied wish is omitted after it is known. The simulated first offer agrees with the existing key.

### Wage and buyer incentives

The incumbent has no acceptance message. For an assigned and delivered job with no extra text, expected helper surplus over outside work is wage − 8 − 16/3 − 50 × price. Rounding gives 0.9667 dear and 1.0367 cheap. For this calculation the selected place must be independent of hidden effort, as under the ranking script. The difference is 0.07 coin per round. Each extra hand-in word costs 0.12 dear or 0.0012 cheap, so nine extra words exhaust the dear surplus. For an idle paid round the surplus is wage − 16/3, about 11.97 and 9.07 respectively. The formula approximately matches full-service pay. It does not equalize the cost of retaining an idle worker or cover arbitrary communication.

The upstream table begins without a helper. I reproduced 13.08 vs 10.22 dear and 21.55 vs 25.91 cheap. The following comparison starts with one, matching the current study. Entries are buyer coin per round averaged over eight rounds.

| Price | Retain | End | Retain minus end, paired 95% interval | Gap at fixed wage 14.4 | Gap at fixed wage 17.3 |
|---|---:|---:|---:|---:|---:|
| .06 | 14.096 | 10.477 | +3.620 [3.473, 3.766] | +6.157 | +3.620 |
| .0006 | 22.371 | 25.678 | −3.307 [−3.391, −3.223] | −3.307 | −5.845 |

Retention won 397 of 400 dear histories and zero cheap histories. At the dear price orders beat targeting one helper with a four-coin markup. At the cheap price buying named jobs from all beat keeping the incumbent while buying the second job. A fixed initial wage changes the gap by seven eighths of the wage adjustment because ending still pays round one. Direct engine runs at both fixed wages verified that identity. These policies do not react to balances.

Training used 40 separate histories. The challenger tried markups 0, 3, 4, 6, 7 and 10 covering the effort and outside-income differences, one or two recipients when retaining and up to three when ending, and offer margins zero or four. It uses current rankings and public contracts. No challenger selected on the training block improved the held-out means over the upstream winners. The paired t intervals describe 400 shared histories with fixed scripts. They do not measure model behaviour, prove optimality or establish a causal effect of word price alone when the initial wage also varies.

### Reproduction

[Scripted cases](h6_orders_stress_results/boundaries.json) · [Buyer estimates](h6_orders_stress_results/pay.json). Run on this branch with editable dev dependencies. The snapshot test documents current behaviour at the audited revision. Update its expectations if the classifier or gate is corrected. The original reading check returned zero errors over all 320 control panels. 164 Orders, 15 quiz and five audit tests passed.

```sh
python -m pytest -q engine/tests/test_orders.py engine/tests/test_orders_quiz.py scripts/astra/test_orders_stress.py
python -m scripts.swarm.orders.reading
python -m scripts.swarm.orders.players
tmp=$(mktemp -d)
python -m scripts.astra.orders_boundaries "$tmp/boundaries.json"
python -m scripts.astra.orders_stress "$tmp/pay.json"
diff -qr "$tmp" docs/plans/h6_orders_stress_results
```
