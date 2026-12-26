# A continuing job is different from a continuing contract

**Scripted simulations — no LLM decisions.** Independent measurement check on d72808d, [definitions frozen at 85b6486](h6_lineage.md). The first model study remains on hold. Three inherited worlds, each replayed under three policies. This is a test of what the measures classify. The policies decide how to hire.

## What survives the handover?

| Seat policy | Term share of hired hours, days 41–80 | Days 81–100 | Pairs with immediate continuation, days 41–100 | First term pairs |
|---|---:|---:|---:|---:|
| No discretionary actions | 100% | Undefined | 0 | 0 |
| Day hiring | 31.7–34.6% | 0% | 0 | 0 |
| Retain workers | 64.1–65.7% | 62.4–65.4% | 15–21 | 6–7 |

Ranges across three matched seeds. Even an active policy committed to day hiring appears to maintain substantial employment while old commitments run off. Under silence the late denominator is zero. Under day hiring there are still 8,614–9,492 hours of spot work in that window. Both have zero late term hours. One has an active labour market and the other has none.

The retained workforce has a stable aggregate term share across windows, but the first includes 6,384–7,233 inherited hours per world. The late share includes overlapping commitments and interrupted relationships. It cannot be read as a renewal rate. Under the strict expiry test 15, 16 and 21 distinct pairs continued. Of those, 15, 16 and 20 had already delivered term work before day 41. These are counts without a denominator of feasible opportunities. No claim about willingness follows.

## Where did new relationships come from?

Of 19 first term pairs across the three worlds, 18 delivered work under their initial agreements on at least five of the first ten days. The last was too recent to classify. Every pair had already traded labour by the day before its first term delivery. The 19 observations share three histories. Neither repeated performance nor the counts establish an independently invented institution.

Exploratory timing check added after observing those 19 conversions. Eight pairs had already traded spot labour before takeover. Eighteen traded spot labour before the earliest offer leading to their first delivered term agreement (6, 6, 6). One had no such trade before the offer. Order within the same day follows execution order. This does not establish that familiarity caused hiring. The scripted policies and restricted local pools could produce the same pattern by chance. Compare against eligible pairs with equal opportunities before testing preferential selection. The timing replay reproduced every original summary value.

## How to use this result

The [independent reading procedure](h6_institution_reading.md) and [coding sheet](h6_institution_reading.csv) address rules beyond the supplied contract menu. Keep the following separate in future runs.

- **Continued execution.** Yesterday's contract can still compel work today.
- **Renewed agreement.** A new offer and acceptance connect two seats that delivered through expiry. Check feasible exits, arrears, controllers and wage receipts separately before calling this voluntary.
- **Adoption.** A pair first uses an existing contractual form, sometimes after repeated spot exchange.
- **Candidate emergence.** Participants establish a previously absent rule, recognize it independently, act on it at a cost and spread it beyond the original parties. Verify each link against the record. The scripted fixture supplies no test of spontaneous authorship.

## Reproduction and limits

Run `python -m pytest -q scripts/astra/test_lineage.py` and `OPENBLAS_NUM_THREADS=1 python -m scripts.astra.lineage > /tmp/lineage.json` from this branch. Compare the output with [the compact summary](h6_lineage_results.json). Python 3.12, two workers. No raw histories saved. No edits to Transition.

The [observer](../../scripts/astra/lineage.py) reads actual hours at dawn with a Python line trace specific to this revision. It records both sides of successful immediate exchanges, including grain payment. Ignore the next dawn prepared after day 100. Daily term totals match the four-decimal engine ledger. The initial reconciliation tried full precision against rounded values and stopped on day 5 (306.6808526769231 versus 306.6809). The corrected comparison uses exactly the ledger's rounding. All instrumented logs and daily histories match fresh, uninstrumented engine runs exactly.

The category follows the contract and current seat pair from first delivery. Changed parties relative to original issue are a separate overlapping flag. No changed-origin hours occurred here. Overlap uses scheduled end dates and can include a contract that ceased delivering early. A return can reflect missed work or a true gap. Several lots on one start day are one pair. First-agreement persistence excludes later contracts. A pair may appear in multiple categories across time. Welfare is the engine measure over days 41–100. The silent control has no thinking charge and differs from the earlier synthetic reply audit. No welfare comparison identifies a policy effect.
