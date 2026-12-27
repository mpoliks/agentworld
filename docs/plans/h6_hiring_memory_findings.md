# Scripted simulations — no LLM decisions

## Can later hiring reproduce earlier experience?

**The primary test was inconclusive.** With 20 games of memory, early exposure raised late targeted hiring by 4.01 percentage points on average (paired 95% interval −1.65 to +9.67). This misses the positive lower bound specified in the [exploratory plan](h6_hiring_memory.md) at e53747f. Seventeen histories rose, nine fell and 70 tied. Thirty histories differed in at least one decision about targeting, including four with equal shares.

The original exposure records had expired by game 41. The gap was +9.79 points in games 41–60, +5.65 in games 61–100 and +4.01 in games 101–120. This sequence is descriptive. Compared directly with cumulative memory, the late gap changed by −2.45 points [−9.87, +4.97]. We cannot conclude that rolling memory erased or reliably weakened the effect.

## Games 101–120

Each row compares 12 randomly scheduled targeted assignments by game 20 with free choice under the same memory rule. At .06 per word, ten overhead words give the diagnostic setting. The standard setting uses 25. Intervals describe paired differences in percentage points.

| Words | Memory rule | Exposed | Free | Gap [95% interval] | Higher / tied / lower |
|---:|---|---:|---:|---:|---:|
| 10 | Rolling 20, primary | 19.22% | 15.21% | +4.01 [−1.65, 9.67] | 17 / 70 / 9 |
| 10 | Cumulative | 12.45% | 5.99% | +6.46 [0.99, 11.93] | 8 / 86 / 2 |
| 10 | Rolling 40 | 29.69% | 12.81% | +16.88 [9.37, 24.38] | 34 / 53 / 9 |
| 10 | Delete games 1–20 at game 61 | 22.14% | 9.64% | +12.50 [5.90, 19.10] | 20 / 74 / 2 |
| 10 | Helpers forget first | 11.25% | 6.67% | +4.58 [0.60, 8.57] | 5 / 91 / 0 |
| 10 | Buyer forgets first | 15.83% | 8.49% | +7.34 [2.02, 12.67] | 11 / 84 / 1 |
| 10 | Both forget together | 5.78% | 5.78% | 0 [0, 0] | 0 / 96 / 0 |
| 25 | Cumulative | 4.01% | 4.01% | 0 [0, 0] | 0 / 96 / 0 |
| 25 | Rolling 20 | 7.60% | 7.66% | −0.05 [−0.16, 0.05] | 0 / 95 / 1 |

**Later activity can carry information forward.** One-time deletion leaves only games 21–60 available at game 61. In the staggered tests, one side starts fresh at game 41 and the other at game 61. Both sides then lack original records, yet some paths still differ. The first side could have learned from the second during their overlap. By contrast, simultaneous erasure made all 5,760 matched post-reset game records identical, as expected given shared shocks and no other persistent economic state. This is a control for implementation leakage. The simulation changes knowledge only, without demographic replacement, transfers of capital or explicit teaching.

**Forgetting also changes exploration.** An option with no retained example is tried before the buyer uses its estimates. Late in the rolling 20 condition this occurred in 4.27% of exposed and 4.38% of free games, versus 0.68% and 0.89% with rolling 40. Retained earnings and successful bid counts also change. The larger rolling 40 effect is secondary and does not establish an optimal memory length. The 25-word sensitivity covers cumulative and rolling 20 only.

**Distribution matters.** Under rolling 20, late standing agreements fell 6.30 points. Buyer net coin per round rose 0.045 [−0.055, 0.144], combined helper earnings fell 0.130 [−0.247, −0.014] and joint coin changed by −0.085 [−0.201, 0.030]. Under rolling 40 the joint estimate was +0.217 [0.044, 0.390]. These secondary outcomes do not show a consistent welfare benefit.

## Interpretation and reproduction

96 independent matched histories across 18 conditions yield 207,360 six-round game observations. Identical inputs within each history reuse deterministic calculations. A separate full test history matched uncached replay. The 95% t intervals use 95 degrees of freedom. Only the late rolling 20 contrast at ten words was primary. Secondary intervals are unadjusted. No result establishes permanent organization. A follow-up should compare rolling 20 and 40 at both prices on fresh histories while separating the forced retry of forgotten options from the expiration of earnings information.

[Window estimates and paired quantiles](h6_hiring_results/contrasts.csv) · [Paired changes relative to cumulative](h6_hiring_results/relative_to_cumulative.csv) · [Counts of differing targeting sequences and shares](h6_hiring_results/paths.csv). Shares are fractions, messages and bids per game, earnings and receipts per round. Missing means that the buyer lacks an example of at least one option.

From an editable dev installation at the results revision, use fresh paths and one process. Resume only identical checkpoints.

```sh
python -m scripts.astra.hiring_memory ../h6-hiring-memory-96
python -m scripts.astra.hiring_summary ../h6-hiring-memory-96 ../hiring-check
diff -qr ../hiring-check docs/plans/h6_hiring_results
python -m pytest -q engine/tests/test_orders.py scripts/astra/test_{orders_audit,buyer_welfare,adaptive_bids,venue_learning,exposure,hiring_memory}.py
```
