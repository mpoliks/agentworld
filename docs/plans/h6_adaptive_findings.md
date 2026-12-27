# Scripted simulations — no LLM decisions

## When counteroffers become costly

In games 41–60, buyers used a standing agreement in 46.93% of games with learning helpers and 10.31% with helpers who always countered when eligible. The paired increase of **36.61 percentage points** (95% interval 28.48 to 44.75) meets the [prospective criterion](h6_adaptive_bids.md) frozen at e146207. Of 96 histories, 58 rose, 36 tied and two fell. The median change was 22.5 points.

This result concerns a short message overhead chosen for diagnosis. At the upstream overhead the increase shrank to 4.01 points, with 89 ties. No change appeared with cheap messages.

| Games 41–60 | Always counter | Learn | Difference in points (95% interval) |
|---|---:|---:|---:|
| 10 words at .06 | 10.31% | 46.93% | +36.61 [28.48, 44.75] |
| 25 words at .06 | 85.26% | 89.27% | +4.01 [0.71, 7.31] |
| 10 words at .0006 | 5.10% | 5.10% | 0 [0, 0] |

In every one of 74,880 games, the qualifying signature and subsequent deliveries agreed exactly with choosing the orders policy. This is selection from a supplied menu. The test provides no independent evidence of inventing a firm, exercising authority or surviving across games. Each six-round game resets the economy. Only private estimates carry over. The same 96 histories supply every condition, including the exploratory checks. Intervals use paired history means and a t critical value of 1.98525 with 95 degrees of freedom. Only the first row is primary. Other intervals are descriptive without multiple comparison correction.

## What learning explains

With a fixed broadcast buyer, always-counter helpers won 10.42% of late bids. At .06 and ten words, the break-even probability is approximately 54.55%. A helper starting at 50% already declines except for exploration. Its bid rate fell from 13.94% of eligible occasions in games 1–10 to 10.03% late. Starting at 75% it fell from 25.02% to 10.06%. Both end near the imposed 10% exploration floor. Rates pool opportunities. The outcomes of bids that were withheld remain unknown.

The exploratory belief controls added during execution at e7c0ae7 reveal a sign change with adaptive buyers. Starting at 50%, updating **reduced** standing agreements from the frozen 55.42% to 46.93% (−8.49 points, interval −14.09 to −2.89). Starting at 75%, updating **increased** them from 10.31% to 39.48% (+29.17 points, interval 21.32 to 37.01). At this price frozen 75% always bids. Removing counteroffers altogether produced 72.40%. A rule that permits refusal explains part of the primary effect. The direction of updating alone depends on the starting belief. Pooling success across targeted and broadcast opportunities may conceal profitable bids in one venue.

## Who benefited?

At the diagnostic price, late buyer earnings fell in all 96 histories by an average 1.282 coin per round. Moss, Reed and Fern gained 0.427, 0.462 and 0.490 on average, although 11, 13 and 9 histories respectively recorded losses. Failed bid expense fell by 0.822. Customer receipts fell by 1.280. Combined net coin changed by +0.098 [−0.115, +0.311], falling in 49 histories and rising in 47. This comparison changes both bidding and buyer choices. It cannot identify a causal return to a standing agreement in isolation. Net coin excludes any unpriced customer surplus.

The next useful scripted check would separate estimates by type of invitation, holding prior strength, exploration and the buyer rule fixed. Test whether helpers keep bidding on targeted invitations while abandoning broadcasts.

## Reproduction

Use an editable dev installation at this branch revision and fresh paths. Reuse checkpoint directories only for resuming the same code and settings. The scripts patch module constants within one process, so do not interleave generators.

```sh
python -m scripts.astra.adaptive_bids ../h6-adaptive-96
python -m scripts.astra.bid_priors ../h6-priors-96
python -m scripts.astra.bid_summary ../h6-adaptive-96 ../h6-priors-96 ../bid-check
diff -qr ../bid-check docs/plans/h6_bid_results
python -m pytest -q engine/tests/test_orders.py scripts/astra/test_orders_audit.py scripts/astra/test_buyer_welfare.py scripts/astra/test_adaptive_bids.py
```

[Window means](h6_bid_results/windows.csv) include counts per game, returns per round and pooled rates, with blank rates for zero denominators. [Paired contrasts](h6_bid_results/contrasts.csv) use mode minus baseline. Quantiles describe history differences. The fixed buyer cannot select orders. No raw histories, model replies or engine edits are included.
