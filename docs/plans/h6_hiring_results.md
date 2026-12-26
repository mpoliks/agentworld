# Does employment survive a change in coordination costs?

**Scripted simulations — no LLM decisions.** Independent exploratory CPU study on Transition b4fe91a. [Hiring plan](h6_hiring_history.md) 17322b1 · [Switch plan](h6_after_switch.md) 842cbf8 · [Hiring estimates](h6_hiring.csv) · [Switch estimates](h6_switch.csv).

The same 16 inherited economies underlie both studies. Each starts with 40 scripted days, twelve households in two countries and scripted governors. A job is a work contract spanning at least five days. We count hours delivered as a share of all hours hired. The weighs script chooses ongoing or day work. Its ownership policy keeps farms under their own management. No separate firms formed and the design cannot establish spontaneous incorporation.

## Who counts whose costs?

128 paths × 160 days, dropping ten inherited days. Average job shares across histories follow.

| Forecast | Today | Words free | Change from original when free, percentage points (paired 95% interval) |
|---|---:|---:|---:|
| Original | 73.97% | 11.11% | reference |
| Change writing only | 73.97% | 16.07% | +4.95 [1.91, 8.00] |
| Farm's own writing and attempts | 73.97% | 10.94% | −0.18 [−1.30, 0.94] |
| Both parties' signatures, writing and attempts | 73.97% | 48.85% | +37.73 [35.11, 40.35] |

Private incidence changes only 22 of 9,600 evaluations on the original free-words paths. Writing alone changes 220, joint accounting 3,973. These are calls to the forecast, including evaluations with insufficient vacancies to post. They are dependent. The two private changes largely offset in the mean. Late private effects vary from −21.22 to +30.39 points across histories (days 136–160). Joint accounting raises employment in every history but the change in food welfare is +.026 [−.014, .067]. Counting both parties' time is an imposed decision rule. No agreement to share costs emerges here.

Both private and joint forecasts assume familiar partners and common terms. The [stranger charge](h6_transition_costs.md) still applies at settlement. Actual fills, direction and opportunity costs can differ from forecasts. This isolates sensitivity to incidence and leaves calibration open.

## What survives when costs become equal?

32 paths × 80 days. Compare current costs until day 35 then free words against free words throughout, using the original script. Both arms share the same schedule after the switch. No pre-switch contract supplied hours in either follow-up window. The before-switch windows matched the first study exactly across all 32 paths for job shares, hired hours, harvest and welfare.

| Days | Switched path | Always free | Job share gap in points (95% interval) | Food welfare gap |
|---|---:|---:|---:|---:|
| 11–35 | 75.01% | 7.11% | +67.90 [64.01, 71.78] | −.237 |
| 46–55 | 7.83% | 9.82% | −1.99 [−7.47, 3.49] | −.143 |
| 56–80 | 12.28% | 9.28% | +3.00 [−2.17, 8.18] | −.016 |

The large initial gap unwound. The late interval allows a modest persistent gap. In the first follow-up, 14 of 16 switched economies had lower welfare (paired mean interval −.219 to −.066) while harvest differed by −.22 [−2.44, 2.01]. The welfare gap narrowed later [−.088, .055]. Food welfare measures the equal daily meal equivalent of household consumption. Stocks and distribution warrant investigation before attributing the lag to employment.

Across **all 80 days**, switched histories averaged 11.94 consecutive terms against .69. This includes the initial high-employment period and cannot identify persistence after the switch. The [external reader](../../scripts/astra/job_continuity.py) groups contracts with deliveries by worker and original counterparty, classifying adjacent contractual dates separately from overlapping terms and returns. Its first term means first observed in this window. It excludes next morning's deliveries beyond the final day. Contracts without a matching written event remain unlinked.

## Scope and reproduction

Intervals are descriptive paired Student t intervals over 16 seed differences with 15 degrees of freedom, unadjusted for multiple outcomes. Windows overlap in the first study. The switch reuses histories, including an unchanged control. No extra independent sample is implied. Event-log length affects randomness after paths diverge. The studies change a forecast or a cost bundle, and cannot identify strategic learning. The 35-day original arm matched the upstream pair scorer on the separate benchmark seed under both prices.

Use fresh directories. Each completed seed is checkpointed. Resume only with the same code and settings. The summaries require all seeds. Null shares stop aggregation. Raw seed tables stay local.

```sh
python -m pytest -q scripts/astra/test_transition_costs.py scripts/astra/test_hiring_history.py
python -m scripts.astra.hiring_history /tmp/h6-long 983210 983225
python -m scripts.astra.hiring_summary /tmp/h6-long /tmp/h6-long.csv
python -m scripts.astra.after_switch /tmp/h6-change
python -m scripts.astra.switch_summary /tmp/h6-change /tmp/h6-long /tmp/h6-change.csv
diff docs/plans/h6_hiring.csv /tmp/h6-long.csv
diff docs/plans/h6_switch.csv /tmp/h6-change.csv
```
