# Scripted simulations — no LLM decisions

## Temporary experience changed later hiring in a minority of histories

At ten overhead words, buyers offered targeted jobs in **20.00%** of games 101–120 after temporary targeted exposure, versus **11.51%** with uninterrupted choice. The paired difference of +8.49 percentage points (95% interval +1.64 to +15.34) meets the [prospective exploratory criterion](h6_exposure.md) at f407377. The last intervention was no later than game 20. Targeting rose in 15 histories, fell in four and tied in 77. The median change was zero. At the standard 25 words all 96 pairs tied on late targeting at an average of 3.96%, entirely from random exploration.

| Free-choice window at ten words | Targeted exposure minus ordinary choice, percentage points | Paired 95% interval |
|---|---:|---:|
| Games 21–40 | +7.92 | +1.84 to +13.00 |
| Games 41–100 | +8.82 | +2.09 to +15.54 |
| Games 101–120 | +8.49 | +1.64 to +15.34 |

Games 4–20 included 12 randomly scheduled assignments in each intervention. Over games 1–20 at ten words the targeted share was 67.92% under targeted exposure and 14.01% under ordinary choice. Compared with 12 broadcast assignments, targeted exposure raised late targeting by 11.04 points [3.62, 18.46]. Shared exploration draws cancel in these differences. Late targeting outside exploration rose from 7.55% to 16.04% of all games. Targeting accounted for a majority of late choices in 18 histories versus nine. Standing agreements fell from 54.06% to 41.09%. Every post-release formation tracked the buyer's supplied orders choice.

## Whose memory carried the effect?

At release we gave one side the estimates and counts from targeted exposure and the other side those from ordinary choice. Both then continued learning. With only buyer memory from exposure, late targeting was 12.50% (+0.99 points relative to ordinary choice, interval −5.01 to +6.99). With only helper memory from exposure, it was 19.90% (+8.39 points, +2.71 to +14.06). This suggests that helpers' learned willingness to counter can change the earnings buyers subsequently experience. It does not isolate a unique causal channel within a history.

Two additional analyses were added after seeing results. The [direct helper-only minus buyer-only comparison](h6_exposure_results/memory.csv) was +7.40 points late [+0.70, +14.09] with 78 ties. The [window comparisons](h6_exposure_results/transitions.csv) show 13 histories with higher targeting in all three windows, three lower throughout and 67 tied throughout. These are shares over windows, not continuous adoption.

## Who gained?

Over games 21–120 at ten words, targeted exposure versus ordinary choice raised buyer earnings by 0.180 coin per round [0.112, 0.248]. The three helpers together lost 0.189 on average [−0.338, −0.040]. Their total rose in 47 histories, fell in 46 and tied in three. Combined net coin changed by −0.009 [−0.162, 0.143]. The earlier [alternating study](h6_venue_findings.md) measured returns within targeted games under regular exposure. Here the buyer can change the mix of arrangements. These estimates include no intervention-period earnings and cannot establish a lifetime welfare gain.

## Scope and reproduction

96 matched histories supply the independent observations. The 88,320 six-round games include six complete paths and two 100-game memory exchanges per history. Intervals use paired history means and 95 degrees of freedom. Secondary intervals are unadjusted. No inference about permanence follows from 100 games. Only private estimates carry over. The buyers select among scripted arrangements and the helper memory categories are given. A useful next test would vary memory length while preserving invitation schedules to distinguish sensitivity to cumulative averages from sustained reinforcement.

[Assignment checks](h6_exposure_results/exposure.csv) · [Window means](h6_exposure_results/windows.csv) · [Paired contrasts](h6_exposure_results/contrasts.csv). Counts are per game and coin per round. Majority is the fraction of histories above 50% targeting. From an editable dev install at the results revision, use fresh paths and one process. Resume only identical checkpoints.

```sh
python -m scripts.astra.exposure ../h6-exposure-96
python -m scripts.astra.exposure_summary ../h6-exposure-96 ../exposure-check
python -m scripts.astra.exposure_diagnostics ../h6-exposure-96 ../exposure-check
diff -qr ../exposure-check docs/plans/h6_exposure_results
python -m pytest -q engine/tests/test_orders.py scripts/astra/test_{orders_audit,buyer_welfare,adaptive_bids,venue_learning,exposure}.py
```
