# Who pays to keep a record?

**Scripted simulations — no LLM decisions.** [Prospective exploratory plan 1c46473](../../plans/h6_accounting.md) · [Runner 2f98d27](../../../scripts/astra/accounting/run.py) · [Paired results](effects.csv) · [First history](path.csv)

**Borrowers paid for shared accounting when it gave them a cheap way to avoid paying twice. They abandoned it when equally reliable bilateral receipts were cheaper.** The experiment supplies the available institutions, their prices, reliability and minimum membership. Participants choose among them. This tests demand and financial viability under those assumptions. It cannot establish spontaneous invention.

## Lending capacity and cost

512 independent histories, 12 matched arms each, 24 participants and 240 rounds. In the high-risk phase, rounds 81–120, the share of scheduled loans that lenders could not fund fell from 22.82% with local methods to 15.84% with all methods. The prespecified paired difference was **−6.97 percentage points** [95% interval −7.37, −6.58]. This includes the effects of earlier choices.

| High-risk condition | Unfunded offers % | Shared accounting % of funded loans | Excess cash transferred per 100 offers | Work spent per 100 offers |
|---|---:|---:|---:|---:|
|Unaided memory only|39.91|0|38.97|0|
|Local records and receipts available|22.82|0|15.27|8.33|
|Full menu|15.84|83.71|2.91|15.56|
|No specialist|17.82|80.22|8.43|12.10|
|No cooperative|14.28|85.40|2.98|16.17|
|Double prices for both services|22.82|0|15.27|8.33|
|Receipts as reliable as specialist|14.28|0|2.98|10.29|
|All methods share unaided error rate|39.91|0|38.97|0|
|Perfect memory|10.01|0|0|0|

Higher reliability has a price. The full menu used 7.24 more work units per 100 offers than local methods and reduced excess transfers by 12.36 cash units. Transfers redistribute balances. Work is actually consumed. Subtracting these figures would misstate social benefit. More loans could be funded, but the model assigns no productive value to credit. Perfect memory still permits failed transfers and subsequent shortages.

## Formation, substitution and exit

| Rounds | Baseline failure per update | Shared % of funded loans | Cooperative active % of rounds | Specialist active % of rounds |
|---|---:|---:|---:|---:|
|1–40|1%|0|0|0|
|41–80|8%|90.43|99.91|0.09|
|81–120|20%|83.71|0|99.97|
|121–160, specialist unavailable|20%|71.23|89.64|0|
|161–200, restored|20%|72.59|0|98.55|
|201–240|1%|0|0|0|

The fall in adoption at higher risk partly reflects who can still pay twice. A borrower with zero cash before the loan cannot overpay and gains nothing from paid protection. There is no direct benefit from maintaining a record for others. At the sampled risks nobody chose paid private maintenance in the full menu. Reversing the clearing order moved 0.0354 payments per 100 offers from specialist to receipts in the medium phase. Mean unfunded rates were unchanged in every phase. This small exception arises when a cooperative misses six pledges but four or five borrowers could still support the specialist.

## A temporary interruption outlasted the service failure

Compared with continuous availability under the same risk schedule, the outage raised unfunded offers by 1.91 points [1.71, 2.11] during the interruption, 2.75 [2.41, 3.08] after restoration and 2.00 [1.68, 2.31] in the last low-risk phase. Only balances carry economic consequences into later rounds. There is no lasting impairment of the technology or memory of prior institutions. These are distributional aftereffects.

**Post-hoc diagnostics using the same histories.** [Code](../../../scripts/astra/accounting/diagnostics.py) · [Results](diagnostic.csv). Giving both arms the local-only balances at the start of round 81 reduced the estimated gain from opening the full menu to 4.60 points [4.30, 4.90]. Extending the paired outage histories by 960 low-risk rounds, the unfunded gap was +1.53 points in 241–280, +0.70 in 441–480 and −0.11 [−0.45, +0.23] in 1161–1200. This provides no clear evidence of an enduring gap at the last window. It does not prove equivalence. The extension adds no independent histories.

## What was optimized?

Each round shuffles participants into 12 lender–borrower pairs. Everyone begins with 12 cash units. A lender with at least six advances six. The borrower tries to pay back on up to three independent 75% opportunities while the obligation is recorded as open and affordable. A successful transfer leaves the entry open with probability q. All claims expire at round end. Cash is conserved and balances persist. Each funded borrower also has one work unit. The price of accounting reduces available output and never changes cash directly.

For pre-loan borrower cash b, expected private cost equals the posted price plus

    6 × [0.84375 q × I(b ≥ 6) + 0.421875 q² × I(b ≥ 12)].

The coefficients are the chances of at least two and three opportunities. The first repayment is common. Borrowers know current reliability, value one retained cash unit and one work unit equally and minimize this round's expected cost. They neither learn prices nor foresee disruptions. Unaided memory, private maintenance, bilateral receipt, cooperative and specialist cost 0, 0.06, 0.14, 0.18 and 0.22. Their residual error multipliers are 1, 0.60, 0.25, 0.12 and 0.04. A cooperative needs six pledges and a specialist four. Failed bids cost nothing. Remove an underfunded option and bid again, cooperative first. These threshold rules permit exit and return without sunk costs. They do not model strategic providers or optimal institution design.

Only the high-risk full versus local funding contrast was primary. Intervals use t(511) on matched histories. Other intervals are descriptive. Conditional shares average within-history shares. CSV rates are per 100 scheduled offers except share_funded, end-of-phase Gini, active fractions and start/exit counts. The first path is seed 922100, with cash in units, counts and costs per round. Historical risk, the outage and service reliability are imposed. The results are separate from the [archived repayment](../settlement/README.md).

## Reproduce

Seeds 922100–922611, scalar check 922000, extra shared stream 922900 for the extension. The main run took about four seconds with one CPU process. Checks cover exact expected costs, funding thresholds, controls, a separate per-person replay of every arm, and balance conservation. The full rerun matched both published files byte for byte.

```sh
d=$(mktemp -d)
python -m pytest -q scripts/astra/{records,settlement,accounting}
python -m scripts.astra.accounting.run "$d"
python -m scripts.astra.accounting.diagnostics "$d/diagnostic.csv"
for f in effects path diagnostic; do diff "docs/research/accounting/$f.csv" "$d/$f.csv"; done
```
