# Cycle 4B · Different futures after equal recovery

[Exploratory design](futures_protocol.md) committed at 31ec12c before simulation.
Same N4 rules. Each formerly served economy is compared with its never-served
counterpart after turn 160. Replayed 16 old origins and 128 fresh ones.
Use independent origins for inference. Repeated futures share a network.

## A network changes who fails together

A severe shortfall means fewer than four of eight orders served in a turn.
For each network enumerate all 64 live supplier sets. A particular set of
size k has probability .65^k × .35^(6−k). Each buyer produces if either
of its two contacts is live. Net welfare is 10 on success and −2 otherwise.
The exact expectation is 8.53 in every case. The network stays fixed. Under
independent future supply the one-turn distribution therefore determines
the distribution of any future sequence of these outcomes.

**Fresh origins.** All 128 paired distributions of order counts differed.
An average 15.28 of 28 buyer pairs changed their number of shared suppliers.
Mean total variation distance was .0929 [.0859, .0999]. This is the largest
difference in probability over sets of output counts, allowing the set to
vary across economies. It has no inherent welfare sign.

| Severe shortfall | Original 16 | Fresh 128 |
|---|---:|---:|
| Formerly served |3.684%|3.644%|
| Never served |3.758%|3.415%|
| Signed difference, percentage points |−.073|+.229|
| Paired 95% Student interval, points |[−.804, .658]|[−.003, .460]|
| Mean absolute change, points |1.081|1.028|
| Higher / lower / unchanged |7 / 7 / 2|66 / 47 / 15|

The fresh interval lies inside the prospective ±1 percentage point band.
The **average** effect meets practical equivalence. Yet in 53 of 128
economies the absolute effect exceeds one point. In 97005 risk rises
from 2.525% to 7.074%. In 97061 it falls from 7.074% to 2.817%.
These are selected extremes. The number U of distinct suppliers reached
changes in 48 pairs. Complete stoppage probability is .35^U. The mean
change was −.005 percentage points [−.042, .031]. Differences in aggregate
welfare SD average +.021 [−.011, .054]. Intervals are pointwise.

## Is this particular to brokerage?

A placebo redraw assigns each buyer an independent random supplier pair,
using the same initial distribution but a separate stream. Relative to the
never-served economy, the redraw's mean absolute severe-risk change was
1.009 points. Rebuilding minus redraw in this absolute measure was +.019
points [−.169, .207]. The signed difference between rebuilt and redrawn
risk was +.171 points [−.067, .409].

The mechanism explains the similarity. Every removal path reached turn
100 with zero direct links. Each buyer picks its first new supplier in
random priority order. It buys the second when the first is offline and
the effort budget permits. Which other supplier it picks depends on
priority, irrespective of the other suppliers' availability. The time
of rebuilding can be shared across buyers, but under independent priorities
each completed pair has the ordinary uniform distribution. Never-served
buyers retain their original uniform pairs. Thus brokerage caused a reset
in these paths. There is no evidence here of a distinctive bias toward
concentrated or fragile networks. This reasoning depends on zero initial
links, exchangeable supply, full access and completed recovery.

## Individual exposure

Of 1,024 fresh buyer comparisons, 64 retained both contacts, 528 shared
one and 432 shared none. Identical sets tied in every simulated future.
For any two sets of size two, swapping their exclusive supplier labels
leaves the shock law invariant and reverses the buyer's welfare difference.
Thus losses and gains are equally likely for every buyer over any horizon.
Shared contacts change dependence between buyers, while each individual's
marginal distribution stays fixed. Durable individual disadvantage in
expectation is ruled out by symmetry under these assumptions. With six
suppliers available all eight buyers can always produce. What changes
is which partial supply states permit that level of production.

## Verification and reproduction

Generate 512 distinct 100-turn futures per origin, keyed by SHAKE256
(domain, origin, future), same supplier shocks across paired arms. The
primary simulation covers 73,728 paired futures. Its fresh signed risk
estimate fell .0149 points below enumeration [−.0290, −.0008]. A second
domain gave −.0095 [−.0248, .0059]. Retain both checks. The first small
discrepancy is detectable pointwise. The exact enumeration is the primary
estimate and bypasses sampling error over future supply. All 64 patterns
were separately forced through the pinned N4 transition code for every
paired network, verifying welfare and unchanged contacts. Original 16
overlaps agree with Cycle 4B. Replaying with exhaustive transition checks
gave byte-identical primary tables to the initial natural continuation check.

From the repository root with Node 18.20.8 and the project Python environment

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=$(mktemp -d)
s=scripts/astra/futures
node --max-old-space-size=64 "$s/study.mjs" "$d/primary"
.venv/bin/python "$s/summary.py" "$d/primary"
node --max-old-space-size=64 "$s/study.mjs" "$d/check" N4/audit/
.venv/bin/python "$s/summary.py" "$d/check"
cmp "$d/primary/laws.csv" "$d/check/laws.csv"
```

[Tables](../../outputs/astra/futures) include probabilities as fractions,
origins, buyer counts over futures and both interval summaries. mcTailGap
and mcWGap are paired per-turn differences. No full paths stored. This is
internal exploratory evidence. No inference about heterogeneous suppliers,
queues, strategic selection or actual economies follows from this design.
