# Who gains from a jointly financed machine?

**Scripted simulations — no LLM decisions.** Independent exploratory study, [plan](../../plans/h6_property.md) committed at 86e8841. The model asks when contributors can afford to share unused capacity. It neither simulates the Sandbox world nor estimates the motives of its inhabitants.

## The financing result

**Contributors can retain exactly the same incentive to invest while serving outsiders with spare capacity.** This holds when releasing unused capacity is costless and contributors are served first. It fails under some additional costs. The result follows from the allocation rule. The grid measures the circumstances under which that difference matters.

Eight identical people face one project. A lottery selects k possible contributors. All must agree and split costs equally. Each person independently requests one service with probability p. Contributors decide before learning demand. There is no resale or outside subsidy. Nobody places any value on ownership itself.

Let A and B be independent binomial counts of requests from k contributors and 8−k others. For capacity C let T=min(C,A+B), M=min(C,A). Under a fair open queue, expected contributor service is k E[T]/8 by symmetry. It is E[M] under both priority and closure. Priority releases T−M units to outsiders. Closure discards them. Thus priority raises aggregate benefit over closure by E[T−M] minus any extra administration cost. Even a small positive release cost can make contributors prefer closure because outsiders receive all the extra service. This incentive depends on the assumed incidence of costs and absence of transfers.

A project clears if F is strictly less than expected contributor service minus administration. Each contributor is pivotal. Under equal administration the funding thresholds coincide for the two managed rules. We break equal-payoff ties in favour of open, then priority, then closed. Switching the latter tie would change the selected rule without changing feasibility.

| Total administration, closed / priority | Open chosen | Priority | Closed | Unbuilt | Only closed financeable | Strict loss vs best financeable |
|---|---:|---:|---:|---:|---:|---:|
| 0 / 0 |61|60|0|71|0|0|
| 0.125 / 0.125 |67|52|0|73|0|38|
| 0.125 / 0.250 |67|0|52|73|7|41|

Each row covers the same 192 parameter combinations. Counts describe the chosen grid. They are not occurrence probabilities. Open administration is normalized to zero. Total benefit subtracts project and administration costs from services delivered. The social comparison considers only alternatives that actually attract finance.

In the last row, 38 of the 52 closures also permit open finance, another seven permit priority finance, and seven require closure under strict participation. In one of those seven, allowing break-even participation suffices for an alternative. This last sensitivity was added after the grid. For example, k=2, C=2, p=1/2, F=0.75 gives contributor service 1 under both managed rules. Closure nets 0.125 across contributors while priority breaks even. Open service for contributors is at most 0.5. At k=8 or C=8 there is no contributor service advantage to restricting access.

## Who loses over time?

At k=4, C=2, p=1/2, F=0.75 and equal managed cost 0.125 we impose each built rule for 100 periods. All three are financeable. The same 128 independent histories supply the paired demand, queue and role draws. The second regime redraws contributors and payment obligations every period. There is no inheritance, saving or endogenous succession.

| Rule | Fixed service HHI | Rotating HHI | Fixed net per person | Mean worst individual net, fixed | Fixed loss at both checkpoints |
|---|---:|---:|---:|---:|---:|
| Open |0.129|0.129|15.16|1.14|3.22%|
| Priority |0.182|0.129|13.60|5.76|0%|
| Closed |0.253|0.130|9.35|0|0%|

HHI sums squared shares of all services received over a history. Equal shares give 0.125. With fixed roles, closure costs 4.24 units per person relative to priority (paired Monte Carlo SE 0.057) and raises HHI by 0.0716 (SE 0.0008). With rotation the HHI difference falls to 0.00089 (SE 0.00013) while the service loss remains 4.25 units (SE 0.061). **Long-run equality can conceal repeated exclusion.** Conversely open access maximizes total service net of costs here, yet fixed contributors can pay more than they receive. Priority improves the mean minimum payoff by 4.62 (SE 0.32) against open. The loss measure checks negative cumulative net at both periods 50 and 100. It misses zero-payoff exclusion and does not imply uninterrupted hardship.

[Exact grid](grid.csv) uses fractions. Each row gives the highest project cost boundary, financing decision, expected net per contributor, total benefit, idle units, reduction in outsider service relative to open, outsider service and contributor share. [Results](results.json) give means and Monte Carlo standard errors across histories, paired differences, and all eight net outcomes for illustrative history zero. The design has no empirical confidence interval for real societies.

## Observational test for completed histories

The published [machine trial summary](../../../outputs/native/machines_trial.json) lacks actor-level events. We cannot independently verify ledger compliance, ownership, or actual exclusion in that trial. This study uses no operator histories.

The [reader](../../../scripts/astra/property/ledger.py) consumes completed JSON with minds and chronological log, without executing embedded programs. Keep generated ledgers private. Each event starts with zero-based log index, day, event, counterparty and observed lock status. Energy movements append direction relative to machine, integer hundredths, maker flag, prior material-builder flag and prior energy-depositor flag. Construction matter remains separate by type. Gross receipt HHI measures direct outflows, including program counterparties. Net energy subtracts direct deposits. Neither accounts for labour, indirect transfers, coercion or residual capital. Machine-to-machine transfers appear on both sides. Do not sum those legs as final consumption.

In paired synthetic records B withdraws 15 and gross receipt HHI is 1 in both. When B supplied 15, B nets zero. When A supplied it, B nets 15. Both records have the same builder, lock and refusal events. A lock records control exercised, a failed open records an unsuccessful attempt, and an explicit locked refusal records a blocked action. None establishes a recognized entitlement.

For a future completed history, freeze a separate declaration table before inspecting subsequent transfers. Record machine, speaker, event index, beneficiaries, cost deductions, share formula, effective interval and whether others assented. Match payments only after the declaration. Leave ambiguous or missing terms unscored. Require repeat enforcement and evidence of recognition before calling a restriction a property right. A useful next test would allow voluntary payments for spare capacity and compare access when outsiders can cover the release cost.

## Reproduce

From the repository root, choose a new output directory. No API key, GPU or model required.

```bash
python -m pytest -q scripts/astra/property
python -m scripts.astra.property.coalition /tmp/h6-property-new
cmp /tmp/h6-property-new/grid.csv docs/research/property/grid.csv
cmp /tmp/h6-property-new/results.json docs/research/property/results.json
```

Independent demand-vector enumeration checks all 256 possible demand profiles for each k, C and p against the binomial calculation. Synthetic fixtures check timing, transfers and failed opens. No claim is made about performance on unpublished records.
