# Scripted simulations — no LLM decisions

## Hiring differences survived the founders but usually faded with repeated replacement

At ten overhead words, 16 of 96 paired economies still differed in targeted hiring during the first window without founders. After three complete replacements only one differed. The [prospective](h6_turnover.md) primary turnover estimate was **+0.52 percentage points** in games 141–160 (95% interval −0.51 to +1.55). This misses the positive lower bound. With continuous participants, the same late contrast was +11.56 points [4.47, 18.66]. Evidence for persistence depends strongly on who retains experience.

## B. Overlapping generations

One role changed hands every ten games starting at game 31. Each successor had a 40-game lifetime, a fresh personal record and the same decision rule. No private records passed to newcomers. There was no entry or exit choice, teaching, inherited capital or continuing contract. Overlap allows newcomers to learn from the behaviour of longer-serving participants.

| Window | Complete replacements by start | Targeted after exposure | Targeted under free choice | Gap in points | Pairs with different targeting sequences |
|---|---:|---:|---:|---:|---:|
| 21–60 | 0 | 18.36% | 11.43% | +6.93 | 30 |
| 61–100 | 1 | 15.91% | 11.82% | +4.09 | 16 |
| 101–140 | 2 | 11.09% | 9.82% | +1.28 | 2 |
| 141–160 | 3 | 9.90% | 9.38% | +0.52 | 1 |

The last window is half as long, giving fewer opportunities to differ. The final estimate comes entirely from ten extra targeted games in one history. The t interval is fragile under such sparse variation. Late standing agreements changed by −0.16 points. Buyer and combined helper net coin per round changed by −0.003 and −0.005 respectively. Joint earnings changed by −0.008 [−0.023, 0.008].

At standard 25-word overhead, no overlapping pair differed in late targeting. The exact one-sided 95% upper bound on the probability of any late sequence difference is 3.07% under independent sampling. Synchronous replacement produced identical outcomes in every one of 19,200 paired games from game 61 across the two overheads. This checks that earlier experience cannot leak through a hidden state.

### Following the last three pairs

At ten words, 93 overlapping pairs already had identical living participants' decision records before game 160. In a [post hoc continuation](h6_turnover_tail.csv), we replayed the other three, checked all original game records and extended to game 320 with fresh shocks. Their records first matched before games 161, 171 and 221. None differed in targeting after game 160. The first replay attempt changed buyer draws when extending the horizon and failed the prefix check. Moving seed mapping ahead of both sides' decisions restored exact replay. The planned runs were untouched.

Under common future shocks equal states stay equal by construction. The result concerns the disappearance of a difference due to early exposure, not the disappearance of targeting itself. It cannot rule out persistence with other lifetimes, communication costs or stores of information. The retry study below uses independent histories and a different horizon.

[Turnover estimates](h6_turnover_results/contrasts.csv) · [Sequence and state checks](h6_turnover_results/paths.csv)

## A. Did forced retries explain the earlier difference?

The [earlier study](h6_hiring_memory_findings.md) suggested that 40 games of memory might sustain a larger exposure effect than 20. The large separation did not recur on fresh histories. At ten overhead words, mandatory retries changed the 40-minus-20 difference in exposure effects by **+2.55 percentage points** [−4.23, +9.33]. This misses the prospective interaction criterion and leaves room for effects in either direction.

| Buyer rule | Memory | Targeting after exposure | Targeting without exposure | Difference, points |
|---|---:|---:|---:|---:|
| Mandatory retry | 20 | 29.32% | 11.35% | +17.97 |
| Mandatory retry | 40 | 31.35% | 12.60% | +18.75 |
| Voluntary rediscovery | 20 | 27.50% | 8.33% | +19.17 |
| Voluntary rediscovery | 40 | 30.52% | 13.13% | +17.40 |

These are games 101–120 at ten words. After initial sampling, voluntary buyers can rediscover forgotten options through 15% uniform exploration. When exploiting they compare only options with retained examples. The intervention on retries mattered mechanically. With 20-game memory and earlier exposure, buyers lacked an example of at least one option in 51.35% of late games under voluntary rediscovery versus 3.59% with retry. All four joint earnings intervals included zero. At the standard 25 words, the four targeting differences ranged from zero to +0.16 points.

[Retry estimates](h6_retry_results/contrasts.csv) · [Paired interaction](h6_retry_results/interaction.csv)

## Reproduction

The [design](h6_turnover.md) was published at 0ec1288 before simulation. Each study uses 96 independent matched histories and 184,320 six-round game observations. Only history contrasts enter the paired t intervals with 95 df. Each study has one primary contrast. Other intervals are descriptive without multiplicity adjustment. The continuation uses seeds 1080000 + 160i + t for zero-based additional game t and original history index i. Use a fresh directory per output and one process with an editable dev installation at the results revision.

```sh
python -m scripts.astra.hiring_retry ../h6-retry-96
python -m scripts.astra.turnover_summary ../h6-retry-96 ../retry-check retry
python -m scripts.astra.hiring_turnover ../h6-turnover-96
python -m scripts.astra.turnover_summary ../h6-turnover-96 ../turnover-check turnover
python -m scripts.astra.turnover_tail ../h6-turnover-96 ../tail-check.csv
diff -qr ../retry-check docs/plans/h6_retry_results
diff -qr ../turnover-check docs/plans/h6_turnover_results
diff ../tail-check.csv docs/plans/h6_turnover_tail.csv
python -m pytest -q engine/tests/test_orders.py scripts/astra/test_{orders_audit,buyer_welfare,adaptive_bids,venue_learning,exposure,hiring_memory,hiring_turnover}.py
```
