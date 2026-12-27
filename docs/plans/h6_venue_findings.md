# Scripted simulations — no LLM decisions

## Helpers learned where bargaining paid. Buyers rarely tried that route.

With alternating job invitations, recording targeted offers separately from broadcasts raised accepted counteroffers per targeted six-round game from **0.345 to 2.463** in games 41–60. The paired difference was +2.118 (95% interval 1.998 to 2.237), positive in 95 histories and negative in one. This clears the [prospective exploratory criterion](h6_venue.md) published at 47abf7a. Randomly dividing memories produced 0.495, leaving a difference of +1.968 [1.850, 2.085] in favour of the informative split.

| Targeted invitations under forced alternation | Pooled | Random split | By audience |
|---|---:|---:|---:|
| Accepted counters per game, games 1–10 | 0.508 | 0.523 | 0.785 |
| Eligible opportunities bid on, games 41–60 | 12.56% | 17.93% | 89.27% |
| Bids accepted, games 41–60 | 91.18% | 91.70% | 91.66% |
| Customer receipts per round, games 41–60 | 14.078 | 14.853 | 24.965 |
| Failed bid costs per round, games 41–60 | 0.007 | 0.009 | 0.045 |

Workers tried more often. Conditional success remained near 92%, though the set of bids changes. The buyer gained 3.845 coin per round and all three helpers together gained 0.315. Thus the buyer received about 92% of the 4.160 increase in combined net coin [3.914, 4.406]. Combined earnings rose in every history for these targeted games. In broadcast games, combined earnings fell by 0.087 [−0.140, −0.034]. Only 26.70% of broadcast bids succeeded with separate memories. These are accounting returns. They exclude any customer surplus and the cost of maintaining extra memory.

## Letting buyers choose changes the conclusion

At ten words and .06, targeted games went from 5.47% to 5.83% under adaptive buyers. The difference was +0.36 percentage points [−0.47, 1.20], with 94 ties. The buyer tries each option once and then explores uniformly 15% of the time, so any one option can get 5% from exploration alone. Rare targeting could limit opportunities to learn. The forced schedule also changes the mix of games, so this mechanism remains a hypothesis.

Standing agreements rose from 48.54% to 52.29% (+3.75 points [0.08, 7.42], 87 ties). Against random splitting the difference was +1.61 points [−2.54, 5.77]. Both policies gave 89.22% at the standard 25-word overhead and 4.58% with cheap communication. These secondary comparisons give little reason to claim that audience information reliably changes organizational form. Every recorded formation matched selection of the supplied orders policy.

## Scope and reproduction

The unit is one of 96 matched histories. Each condition has 60 games per history. The late fixed comparison includes ten targeted and ten broadcast games per history, retaining every zero. Ten conditions yield 57,600 games. Games reset except for private policy statistics. The script checks recipient counts on buyer job offers. Helpers receive the distinction through their programmed memory rule. They do not discover the categories themselves. Targeting also changes who can compete and what messages cost. The comparison changes memory within the same invitation schedule and does not isolate the causal effect of competition itself.

[Window averages](h6_venue_results/windows.csv) report counts per game, coin per round and rates pooled over eligible opportunities or attempts. [Contrasts](h6_venue_results/contrasts.csv) subtract the indicated baseline from separate memory, with paired t intervals across histories and descriptive sign counts and quantiles. Only accepted targeted counters against pooling under forced alternation were primary. Other intervals are unadjusted. This is branch-level exploratory work.

From an editable dev install at 30cfdbd or this results revision, run one process with fresh paths. Reuse checkpoints only for an identical interrupted run.

```sh
python -m scripts.astra.venue_learning ../h6-venue-96
python -m scripts.astra.venue_summary ../h6-venue-96 ../venue-check
diff -qr ../venue-check docs/plans/h6_venue_results
python -m pytest -q engine/tests/test_orders.py scripts/astra/test_{orders_audit,buyer_welfare,adaptive_bids,venue_learning}.py
```

Next test whether a brief randomized period of additional targeted invitations changes later choices once free selection resumes. Compare equal amounts of extra broadcast exposure and ordinary exploration. Score only after intervention and measure who captures any additional earnings.
