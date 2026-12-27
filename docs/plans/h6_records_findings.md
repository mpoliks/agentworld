# Scripted simulations — no LLM decisions

## Commercial records helped buyers. The test did not establish acquired dependency.

The primary result was inconclusive. At ten overhead words, ending access reduced combined net earnings by an estimated **0.106 coin per round** relative to continued voluntary access during games 141–200. The paired 95% interval [−0.228, +0.016] includes zero. Of 96 matched histories, 56 lost, 38 gained and two tied. The upper bound missed the required threshold.

At the standard 25 words, the withdrawal group earned less than the continuation group but matched the late mean joint earnings of its never-served counterpart in all 96 pairs. In this setting a useful service can disappear without leaving a measurable late disadvantage from having used it.

| Combined net coin per round, withdrawal minus comparison | Ten words | Standard 25 words |
|---|---:|---:|
| Continuation, games 101–140 | −0.198 [−0.326, −0.069] | −0.104 [−0.182, −0.027] |
| Continuation, games 141–200 | −0.106 [−0.228, +0.016] | −0.114 [−0.165, −0.063] |
| Never served, games 141–200 | −0.028 [−0.054, −0.002] | 0 [0, 0] |
| Never served, games 181–200 | +0.005 [−0.011, +0.021] | 0 [0, 0] |

The small ten-word deficit against never served deserves attention. Eight histories lost, six gained and 82 tied. The median was zero and no clear deficit remained in the final 20 games. Neither setting met both criteria for acquired vulnerability. The comparison with continued service asks what the archive contributes today. The never-served comparison asks whether past reliance left the economy worse off.

## Who kept buying?

| Voluntary access | Purchases / nonempty files | Four successive purchases / role histories |
|---|---:|---:|
| Buyer, ten words | 214 / 407 | 9 / 96 |
| Helpers, ten words | 536 / 1,081 | 25 / 288 |
| Buyer, 25 words | 166 / 407 | 3 / 96 |
| Helpers, 25 words | 48 / 698 | 0 / 288 |

At ten words buyer roles returned to purchasing 36 times after a lapse and helper roles 65 times. Every voluntary purchase delivered some records, although individual rows were lost. Most roles did not maintain an uninterrupted chain. Handovers are repeated opportunities within a history, not independent samples.

## Distribution and transmission

Across all 200 games, voluntary access versus never served raised mean joint earnings after fees by 0.082 [0.022, 0.142] at ten words and 0.104 [0.072, 0.136] at 25. At ten words buyer earnings rose 0.127 while combined helper earnings changed by −0.045 [−0.106, +0.015]. At 25 words the buyer gained 0.101 and helpers together gained 0.003 [−0.002, +0.008]. The estimates support a buyer benefit. Helper gains remain uncertain. These are aggregate role returns. They do not measure each purchase's causal return.

At ten words the archive increased the estimated late effect of early targeted exposure by 3.68 percentage points [−0.96, +8.32]. At 25 words the difference was zero. There is no clear evidence of stronger transmission of that original hiring pattern. The paid placebo reproduced the never-served gross outcomes. Triple cost prevented all purchases as predicted.

A useful next test would compare a fixed information budget charged to buyers, charged to helpers or shared, holding the contents available for purchase constant. Separate the causal value of access for each side from its willingness to finance the records.

## What is supplied by the experiment?

Each successor can buy a private summary of their immediate predecessor's recent observations. Buyers see how many examples are available for each hiring method. Helpers see counts of games in which their predecessor countered by invitation type. They do not see earnings or successful bid counts before paying. An entrant values the file at 0.90 times the sum of n/(n+5) across types. Each purchase costs 0.30 coin plus 0.03 per row including writing, lifetime storage and reading. The charge is deducted once from the entrant's earnings and aggregate returns. No provider receives those coins. The engine has no cross-game liquidity constraint. The archive consumes accounting resources without displacing physical production directly.

This is a stipulated willingness-to-pay rule. It gives more weight to breadth and discounts repeated observations. A single-type file is purchased only at six to nine rows. At triple cost even three equally represented types cannot qualify. For N total rows, concavity bounds value by 2.7N/(N+15), always below 0.90 + 0.09N. Triple cost is therefore a mechanical negative control. No actor learns whether purchasing paid off or bargains over price. Repeated purchases show the behaviour of this heuristic. They do not demonstrate that a market for information arose spontaneously.

Only records from the previous 30 calendar games can enter a file. Each row has an independent 90% survival draw. Paid surviving rows feed into private estimates until exit. They cannot be sold again. New files can carry the indirect effects of past choices. Withdrawal prevents new purchases from game 101. Existing knowledge expires with its holders by game 131. Each game contains six rounds and resets physical conditions. Neither access nor withdrawal directly changes the hiring menu.

## Evidence and checks

The [prospective exploratory plan](h6_records.md) was published at 8bdcc25. The 96 matched histories are the independent observations. Two overheads, eight arms and 200 games per history give 307,200 game observations. Paired 95% t intervals use 95 degrees of freedom. Only withdrawal versus continuation over games 141–200 at ten words is primary. Secondary intervals are unadjusted. No test establishes equivalence or permanence.

An exact arithmetic audit identified a potential floating-point purchase at a tie with 25 and five observations of two types. The first run was interrupted after 38 completed checkpoints. All 96 histories were run afresh with the same seeds and exact rational comparisons. No preliminary histories entered the estimates.

[Returns and paired differences](h6_records_results/contrasts.csv) · [Adoption by role](h6_records_results/adoption.csv) · [Purchases by successor generation](h6_records_results/cohorts.csv). Net coin is per round after fees. Joint is before archive fees. Named helper columns track roles across generations. Eligible counts nonempty files, including potential files when access is blocked. A chain requires purchases by the first four successors in one role. Only one role per history has a fifth handover within the horizon. Lapses include unavailable files. Declines of nonempty files reflect voluntary refusal only when access is open.

From an editable dev installation at the results revision, use one process and fresh paths. Reuse an existing checkpoint directory only for the same settings and code.

```sh
python -m scripts.astra.commercial_records ../h6-records-exact-96
python -m scripts.astra.records_summary ../h6-records-exact-96 ../records-check
diff -qr ../records-check docs/plans/h6_records_results
python -m pytest -q engine/tests/test_orders.py scripts/astra/test_{orders_audit,buyer_welfare,adaptive_bids,venue_learning,exposure,hiring_memory,hiring_turnover,commercial_records}.py
```
