# CPU cycle 2 · exploratory protocol before simulation

Base a5d902b. No change to canonical code or baselines. This branch records
a prospective internal replication. The shared plan requires a merged design
for formal confirmation. No such claim is made here.

Use world seeds 71001–71006 for discovery and 72001–72012 once for held-out
validation. Population seed s+7. Freeze comparisons before reading the latter.
Each cell covers 30 steps with 600 human and 6000 agent prototypes and
20000 candidate pairs per step, or twice each. Both sizes support the graph.
Use per-component streams. Compare global/stack sampling with sector-block
locality (degree 14, local probability .85, intra-sector .75), holding correlated
t noise and Hawkes folding fixed. Match the saved 1000-evaluation candidate
to Paradise within each cell. Include Baroque Cathedral as a scale control.

Let H denote represented humans, W total mass, m attempted draws, q the
engine's actual ordered-pair law and b=w_i w_j/W. For outcome y (zero
for rejected trades), canonical expected flow is m E_q[b y]. With fixed class
shares and pair law, multiplying prototypes by r and draws by k multiplies
flow by k/r². Graph changes can also shift q. Compare the canonical ledger
with two per-step budgets of H attempts, a reporting unit independent of m.

- Mass ratio uses H sum(b y)/sum(b). It preserves the relative weighting of
  encountered pairs, targets the b-tilted distribution and has finite-sample
  ratio bias. The denominator includes rejected attempts.
- Draw mean uses H sum(y)/m. It targets q directly, including its locality
  and class rates. Neither is an estimate of uniform random matching.

Validate on exactly enumerable nonuniform economies and compare the engine
path with a direct World run. Record EBI, per-human credited surplus and
pre-credit net surplus. Use paired means with percentile bootstrap intervals
(20000 resamples, fixed RNG 20261216). No pooling of repeated seed cells.

For the saved candidate vary maximum fold depth 0,1,2,4,6 and absorption
0 through .6 on a log-dense grid including the saved value. Compare against
same-cell Paradise and depth zero. Locate first break-even against Paradise
on [0,.6] by bisection. Keep shock prefixes matched across depths. Include
a zero-benefit null, a no-fold null and a constant nominal multiplier of one
in place of three. Report binding cap fraction. The material proxy excludes
the stipulated productive credit. It is not physical consumption.

Held-out checks at each resolution and topology under all three ledgers:
does the depth-six saved candidate beat Paradise on mean credited surplus,
does the mean margin reverse without credit, and is the depth-six absorption
crossing below depth two? Report missing crossings, paired intervals and
exceptions. For normalization report doubled/base welfare ratios and direction
of network contrasts. Do not select settings or change thresholds on holdout.
