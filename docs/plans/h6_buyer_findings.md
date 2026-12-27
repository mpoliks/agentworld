# Who pays for bargaining?

**Scripted simulations — no LLM decisions.** Independent study of Orders or Offers at 756840b. [Held-out plan](h6_buyer_welfare.md) frozen at a51391e. [Exploratory deviation plan](h6_counteroffer.md) at ab760d4. No changes to the registered game or its reading.

**The buyer can earn more while the four participants jointly earn less. Every helper has an incentive to abandon the particular bidding rule that supports this outcome.** The experiment supports a conflict between payoffs under assigned scripts. It does not show that individually optimizing players would sustain the conflict.

## Held-out result

At .06 coin per word, ten fixed words per message and an inherited helper, the buyer's best strategy on 200 training histories was to broadcast named jobs. The joint choice was standing orders. Both were fixed before testing on 1,200 fresh matched histories. Each history has six rounds. Entries are average net coin per round relative to starting balances. The incumbent works through the first round, including when notice is given.

| Outcome | Standing orders | Broadcast jobs | Paired change (97.5% interval) |
|---|---:|---:|---:|
| Buyer | 8.851 | 9.379 | +0.528 [0.472, 0.584] |
| All four combined | 29.631 | 27.234 | −2.397 [−2.488, −2.306] |

Both prespecified conditions hold. Intervals use normal critical values on paired differences across histories, adjusted for the two primary outcomes. Buyer and joint paired standard deviations were .865 and 1.403. The uncertainty reflects generated histories under fixed rules. It says nothing about variation across models or real economies.

The buyer gained in 868 histories. In 803 of 1,200 the buyer gained and joint earnings fell. The 5th, 50th and 95th percentiles of joint change were −4.494, −2.520 and +.053. The incumbent lost in 1,194 histories and averaged −2.517. The two other helpers together averaged −.409. All four never strictly gained together under broadcast relative to standing orders in this comparison. Individually targeted offers did yield unanimous gains in six histories.

## Accounting

The buyer saves 4.450 in pay, loses 2.161 of customer revenue and spends another 1.761 on communication. The saved pay is a transfer. Once both sides are counted the following components determine the joint change.

| Component | Contribution per round |
|---|---:|
| Customer revenue | −2.161 |
| Earnings from outside jobs | +2.050 |
| Lower effort costs | +1.385 |
| Additional buyer communication | −1.761 |
| Additional helper communication | −1.911 |

Components are rounded. Each simulated ledger reconciles to the four ending balances. The buyer's extra return disappears if its objective gives a weight of .181 to a coin earned by helpers relative to one of its own. This is a break-even calculation. No such preference is assumed. The joint measure includes outside earnings, excludes customer surplus and is not a comprehensive measure of welfare.

## When the result fails

* Across [24 exploratory settings](h6_buyer_results/grid.csv) the private and joint rankings disagree in five. The disagreement occurs at dear speech with overhead 5 or 10 under either starting state, plus 15 without an incumbent. At the registered 25 words both prefer orders when speech is dear and broadcast when cheap. At cheap speech the rankings coincide throughout. The ten-word setting was chosen because of the earlier audit. There is no general conflict across prices.
* Keeping choices fixed and removing the real cost of failed helper counteroffers recovers 1.245 coins but leaves a joint loss of 1.153. This is a hypothetical resource saving. A cash reimbursement by the buyer would only redistribute the cost.
* Allow helpers to accept adequate bids but suppress all counteroffers. The buyer's broadcast advantage reverses to −.976 and the joint gap becomes −2.772. Both prefer standing orders. Targeting one helper with the original responses yields +.315 for the buyer and −1.376 jointly.

## Would any helper volunteer for this?

A separate 300-history exploration crossed three buyer strategies with eight helper response profiles. Each helper can keep the scripted counteroffer or remain silent when an offer is inadequate. If the others keep bidding and the buyer broadcasts, the gain from individually switching to silence is +.379 for Moss, +.374 for Reed and +.369 for Fern per round. Each helper can still accept an adequate offer.

| Helper | Accepted counteroffers | Unsuccessful |
|---|---:|---:|
| Moss | 88 | 642 |
| Reed | 74 | 622 |
| Fern | 72 | 614 |

The [script](../../scripts/swarm/orders/players.py#L45) asks for one coin above the helper's break-even amount. Acceptance leaves +1 relative to outside work after effort and two messages. Rejection leaves −1.20 for the message sent. Thus expected gain per attempt is 2.20p − 1.20. Break-even acceptance is 54.55%. Actual acceptance was 234/2,112 = 11.08%. The [ledger check](../../scripts/astra/offer_incidence.py) reproduces each individual deviation gain from those counts. The attempts are clustered within histories.

Only standing orders paired with three silent fallback policies has no strictly profitable unilateral policy change in these sample means. The helpers are indifferent between their fallback rules when the buyer maintains the incumbent. This is a weak result in a small policy menu. No bargaining over the standing wage, strategic bidding, helper exit optimization, learning or equilibrium selection was implemented. The question for model play is whether helpers condition bids on past success or cease replying. Track rejected offers and outside opportunities by helper before interpreting a buyer's gains as a collective advantage.

## Reproduction

[Main comparisons](h6_buyer_results/summary.json) · [All 24 strategy profiles](h6_buyer_results/deviations.json). Counter bits follow Moss, Reed, Fern. One means the standard helper policy. The grid reuses the first 240 held-out histories. The 300 deviation histories are separate. A first aggregation failed on the buyer's label before emitting results. The label was fixed and the same scripted seeds rerun without changing criteria. Run sequentially because overrides are process-local.

```sh
python -m pytest -q engine/tests/test_orders.py scripts/astra/test_orders_audit.py scripts/astra/test_buyer_welfare.py
d=$(mktemp -d)
python -m scripts.astra.buyer_welfare "$d/res"
python -m scripts.astra.counteroffer "$d/res/deviations.json"
python -m scripts.astra.offer_incidence "$d/res"
diff -r docs/plans/h6_buyer_results "$d/res"
```
