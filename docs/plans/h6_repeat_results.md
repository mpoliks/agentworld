# Does prior day work explain the choice of a longer contract?

**Scripted simulations — no LLM decisions.** No inference. The original model study was held. [Design](h6_repeat_exchange.md) and [authority calculation](h6_authority.md). Exploratory diagnostics, pinned to d72808d.

**Revision boundary.** During this study [0067c4e](https://github.com/mpoliks/agentworld/blob/0067c4e/docs/plans/transition.md#after-the-review-the-same-agents-twice) proposed a smaller paired world with changed visibility, accounting and job duration. The estimates here describe only the older revision. For that new design, log the actual offers shown, remaining lots, eligibility, prior contact, ordering, refusals and signing attempts. Recheck both choices on private copies immediately before execution. Distinguish loss of opportunities between viewing and acting from rejection of an accessible partner. Do not transfer the old unrestricted-view assumption.

## The earlier 18 of 19 has an opportunity explanation

In the [earlier replay](h6_lineage_results.md), 18 of 19 new term pairs had previously traded labour by the day before the offer. At the moment of signing, 18 decisions had only one eligible employer for that amount of work. The remaining decision had two familiar employers. No worker faced a choice between a familiar and an unfamiliar employer within these matched sets. The count was entirely predicted by the opportunities.

| Histories | First term pairs | Previously traded | Expected with uniform employer choice | One eligible employer | Mixed familiarity | Familiar selected in mixed sets |
|---|---:|---:|---:|---:|---:|---:|
| Original three | 19 | 18 | 18 | 18 | 0 | Undefined |
| Six fresh, baseline | 39 | 35 | 35 | 34 | 2 | 1 |
| Same six, no meeting charge | 41 | 37 | 37.5 | 36 | 1 | 0 |

Only the mixed sets can directly distinguish familiarity from its absence. The two baseline observations split evenly. No meaningful test of preference is possible. Removing the charge for meeting unfamiliar partners did little to expand the choices in these samples. This intervention applies across transactions, so it can also change the economy leading up to an offer. Physical work, writing, decision costs and other frictions remain.

| Fresh seed | Starts, baseline → no meeting charge | Observed minus expected familiar, baseline → no charge |
|---|---|---|
| 982101 | 3 → 4 | 0 → 0 |
| 982102 | 4 → 3 | 0 → 0 |
| 982103 | 7 → 9 | −0.5 → −0.5 |
| 982104 | 11 → 11 | +0.5 → 0 |
| 982105 | 5 → 5 | 0 → 0 |
| 982106 | 9 → 9 | 0 → 0 |

Paired change in starts averaged +0.33 per world, range −1 to +2. The familiarity residual shifted by −0.083 per world on average, range −0.5 to 0. The independent units are six worlds. Both arms share their histories before day 41. No rate estimate from pooling the jobs is warranted.

## The comparison

The retained-worker script posts 40-day offers as a function of farm labour needs. Workers scan visible offers in order and apply a pay threshold and available-hours constraint. The engine already gives familiar counterparts a possible checking-cost advantage. Hiring policy, offer order, geographical restrictions and the distinction between term and day labour are supplied.

For each worker's first delivered term relationship with a particular employer, go back to the acceptance that created it. Hold worker, instant and number of four-hour lots fixed. Count distinct visible employers with sufficient lots, an acceptable wage, no prior delivered term work with the worker and a possible transaction. Execute alternative offers separately on private copies. The actual choice must succeed. Use labour supplied before each offer, including earlier that day. A set of k employers with f familiar gives f/k expected familiar under uniform choice. Sum across starts. A different feasible quantity, an old employer renewing, an offer yet to arrive and a decision to wait are outside this comparison.

The reference is conditional on signing, the observed quantity and eventual delivery for the selected pair. We check that alternatives could be signed at that instant. We do not know whether they would have been fulfilled. The calculation measures neither preference formation nor a causal effect of earlier work on access to future offers. As a post hoc code control I cleared the investor’s inherited work restrictions in a disposable fixture, supplied ample signing time, and offered two identical four-hour jobs with capacity to accept only one. I crossed both posting orders, both recent-contact labels and both meeting charges (0 and 5). Both offers were executable alone. The worker took the first posted job in all eight combinations. These are deterministic checks of the script, not eight independent experiments. They do not measure effects on earlier posting or on whether a low-resource worker could sign. A future model trial could use these balanced comparisons with identities masked and verify understanding of the option to refuse.

## Implication for Coase and Exocapitalism

A repeated exchange, a longer contract and a transfer of decision rights are three different events. The last requires evidence of who can direct future action without negotiating each assignment. In the [separate decision model](h6_authority.md), duration learning can make authority attractive after several rounds of direct dealing. Independent skill development can remove that incentive. Both organizational forms are available from the outset. Neither study demonstrates spontaneous invention of hierarchy, transferable claims or lift.

## Verification

The [observer](../../scripts/astra/repeat_exchange.py) compares every day and log event with an uninstrumented engine replay under the same policy. All 15 runs matched. Early development stopped on unpacking four-field event records as triples. This was fixed before any fresh history was completed. The positive choice fixture initially lacked enough hours to execute one offer. The test now supplies ample time to isolate quantity and wage filters. The pinned engine was unchanged.

Run with Python 3.12 from this branch. Two workers. Output rows contain only aggregate counts and sorted triples of eligible employer count, familiar employer count and whether a familiar employer was chosen. No names or transcripts.

```sh
export OPENBLAS_NUM_THREADS=1
python -m pytest -q scripts/astra/test_lineage.py scripts/astra/test_repeat_exchange.py
d=$(mktemp -d)
for group in old fresh; do
  python -m scripts.astra.repeat_exchange "$group" > "$d/$group.jsonl"
  cmp "$d/$group.jsonl" "docs/plans/h6_repeat_data/$group.jsonl" || exit 1
done
```

[Original checks](h6_repeat_data/old.jsonl) and [fresh matched checks](h6_repeat_data/fresh.jsonl).
