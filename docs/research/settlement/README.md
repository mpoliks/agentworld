# When the payment clears but the record stays open

## Archived model decisions | A stale entry survived two mornings

In the [200-being record](https://github.com/mpoliks/agentworld/blob/8dd51b6/docs/plans/sandbox.md), Juna gave Yovis six fibre on day 39. There are exactly three successful direct gifts between the pair. Both returns of six cite that same transfer. The [chronology check](../../../scripts/astra/settlement/episode.py) adds evidence about the intervening record.

| Day | Event | Zero-based log index |
|---|---|---|
|39|Juna gives six. Yovis writes down the debt.|56388, 57272|
|40|Yovis records it as still unpaid. The replacement memory has 890 characters.|58557|
|41|Yovis transfers six and describes the debt as cleared.|59666|
|42|A give attempt mentioning Juna fails because of distance. The intended amount and purpose are unknown.|61006|
|43|Yovis transfers another six, then writes that the debt was paid in full.|62300, 62626|

Yovis was awake with 890 characters on mornings 41, 42 and 43 (59030, 60332, 61642). There is no intervening successful memory rewrite. The [runner](https://github.com/mpoliks/agentworld/blob/8dd51b6/scripts/swarm/native/sandbox_run.py#L91) starts a new conversation each day and the [view](https://github.com/mpoliks/agentworld/blob/8dd51b6/scripts/swarm/native/sandbox.py#L805) includes memory and recent communications. The outgoing transfer did not automatically update the written obligation. This supports a stale-record explanation. We cannot infer what Yovis relied on or what a corrected prompt would have changed. One episode cannot establish prevalence.

## Scripted simulations — no LLM decisions

[Prospective exploratory plan ebea770](../../plans/h6_memory.md) · [Simulation](../../../scripts/astra/settlement/run.py) · [All 64 conditions and paired contrasts](effects.csv)

**An independent second record can prevent overpayment. Two copies of the same error cannot.** The experiment tests the consequences of specified record failures in a separate lending model. No rates were fitted to the episode.

With 12 units each, stale borrower records raised the share of unfunded offers from 5.51% to 41.60%. The prespecified paired increase was **36.09 percentage points** (95% interval 35.71–36.47). With 60 units each, the increase was 1.46 points [1.33, 1.58]. More liquidity allowed more duplicate transfers, 18.06 versus 6.49 per 100 offers, while cushioning the loss of lending capacity.

| Record condition, starting at 12 | Unfunded per 100, borrower alone → bilateral check | Excess payments per 100, alone → checked | Unpaid loans per 100, alone → checked |
|---|---:|---:|---:|
| Perfect |5.51 → 5.51|0 → 0|1.47 → 1.47|
| Borrower update fails |41.60 → 5.51|6.49 → 0|0.91 → 1.47|
| Lender update fails |5.51 → 5.51|0 → 0|1.47 → 1.47|
| Independent update failures |41.60 → 18.75|6.49 → 2.29|0.91 → 1.26|
| Shared update failures |41.60 → 41.60|6.49 → 6.49|0.91 → 0.91|
| Missing borrower obligation |22.34 → 22.34|0 → 0|8.83 → 8.83|
| Lender incorrectly marks paid at issue |5.51 → 22.22|0 → 0|1.47 → 8.84|
| Both issuance errors and independent failures |36.72 → 27.86|6.70 → 1.46|7.20 → 14.61|

**A conflict can reverse the recommendation.** With combined faults, requiring both records to agree improved future funding by 8.86 points but raised the gross value of payment errors by 12.98 units per 100 offers [12.21, 13.74]. Payment accuracy and lending capacity can rank the same policy differently. Fewer funded loans also mean fewer opportunities to default. Denominators above include every scheduled offer.

**Distribution.** At 12 units, imperfect borrower updates increased mean final balance Gini from 0.339 to 0.690 and the fraction finishing below their initial balance from 35.4% to 61.1%. Total balances are conserved. The model measures redistribution and ability to fund a fixed transfer. It has no production, consumption, voluntary participation or welfare measure. It cannot establish an economy-wide material loss.

### What follows from the rules

Each of 512 independently seeded histories (921100–921611) shuffles 24 people into 12 ordered pairs each round for 120 rounds. Each lender with six units advances six. The borrower tries to return six on up to three independent opportunities, each available with probability 0.75. Balances persist. Claims expire each round. Only the balances transmit errors into later rounds. Update failures occur with probability 0.2 after a transfer. Issuance errors occur with probability 0.1 per designated party. Perfect records still permit missed repayment when all three opportunities fail.

With enough cash, let q be the probability that a successful payment leaves another payment eligible. For a known obligation the expected number of excess payments is

    P(at least two opportunities) q + P(three opportunities) q²
    = 0.84375 q + 0.421875 q².

A stale borrower acting alone and shared errors under bilateral checking both give q = 0.2, hence 0.185625 excess payments per loan. Independent errors under checking give q = 0.04, hence 0.034425. These differences follow directly from the assumptions. The long-run balance distribution and the frequency of unfunded offers require following the repeated interactions.

A perfect receipt closes the borrower record on payment. A unique settlement key rejects repeats. Both prevent duplicate settlement by construction. Neither repairs an obligation missing at issue. In the borrower-only failure condition both restore the perfect-record funding rate. For 100 offers they avoid 35.56 gross erroneous units at the cost of 93.02 receipt writes or 115.66 key checks. If avoiding one erroneous unit is valued at one unit, break-even costs are 0.382 per write and 0.307 per key check. Bilateral checking breaks even at 0.307 per check here, 0.241 with independent errors and zero with shared errors. These are ratios of means. No operation costs were debited. A blocked request can leave records in disagreement.

### Reproduce

All arms share exogenous schedules within a seed. Intervals use paired history means and t(511). Secondary outcomes are descriptive. The CSV names policy differences relative to solo within each fault and solo-perfect relative to fault-free solo. Operations, disagreements, unpaid, excess and unfunded counts are per 100 offers. Errors are six times unpaid plus excess counts. Below is a fraction. Minimum and maximum are averaged across histories.

The simulation took about six seconds. Exact enumeration of 512 single-claim shock patterns, scalar replay of a separate history (921000) across all arms, and a byte-identical complete rerun passed. The archive is read as data only.

```sh
d=$(mktemp -d)
git show 8dd51b6:outputs/records/native-sandbox-200.tar.xz > "$d/game.tar.xz"
python -m scripts.astra.settlement.episode "$d/game.tar.xz"
python -m pytest -q scripts/astra/{records,settlement}
python -m scripts.astra.settlement.run "$d/effects.csv"
diff docs/research/settlement/effects.csv "$d/effects.csv"
```
