# Cycle 4B · Welfare recovers while relationships remember

**Exploratory CPU evidence, 17 December 2026.** [Methods and earlier
experiments](temporal_methods.md) · [prospective audit](temporal_protocol.md)
· [data](../../outputs/astra/cycle4b) · [code](../../scripts/astra/longitudinal).
No changes to the earlier decision rules or the canonical engine.

**Answer for Marek.** Extending time exposes two kinds of convergence.
Cycle 3 can forget who traded with whom. N4 can permanently remember the
supplier network while forgetting the average welfare shock. In these
economies an institution can remain productive, withdrawal can hurt each
time, and a lasting inability to trade independently can still fail to
materialize. This is conditional on finite interchangeable supply, a fresh
effort budget and no feedback from past earnings.

## What was measured

Two benchmark seeds 94001–2 preceded 16 new exploratory blocks 94101–16.
The latter contain 276 paired jobs, 2,214,080 paired turns including
overlapping prefixes. Only 16 seed blocks inform the main estimate.
First eight for population and N1 checks, first four for 100k. Diagnostic
replays reuse seeds. This is an extension with no fresh confirmatory claim.
Signs are formerly served minus never served, or 20% belief minus continuity
in the risk panel. W is net material value per potential order, including
misses. Intervals are pointwise paired Student 95% intervals over seeds,
without selection or multiplicity correction. Very small panels are descriptive.

### A and B · separate exposure from observation

N4 standard. Enter at 21, remove at 101, observe progressively longer
prefixes of the same paths. Immediate gap over 20 turns −1.248
[−1.422, −1.074]. The columns answer different questions.

| Total turns | Post turns | Seeds | Average gap over all post turns [95%] | Gap in final 20 [95%] |
|---:|---:|---:|---:|---:|
|160|60|16|−.407 [−.523, −.290]|−.028 [−.183, .127]|
|1,000|900|16|−.043 [−.066, −.021]|−.042 [−.297, .213]|
|10,000|9,900|16|−.0027 [−.0108, .0053]|−.183 [−.343, −.022]|
|100,000|99,900|4|−.0012 [−.0077, .0054]|−.056 [−.755, .642]|

The 10k closing deficit is detectable pointwise. It is smaller than the
5% materiality threshold. The paired margin Δ + .05 × late never W has
interval [.093, .400]. At 100k the same margin spans zero [−.342, 1.070].
Four seeds cannot settle that terminal-window test. More turns do not
increase the sample in a fixed twenty-turn window. Averaging all post
turns dilutes a temporary loss by construction.

Hold post duration at 10,000. With 980 and 9,980 served turns, including
the same initial 60 discounted turns, early gaps are −1.185 and −1.223.
Mean post gaps are +.0012 and −.0040. To separate calendar shocks, delay
entry to 9,921 for 80 served turns, keeping withdrawal at 10,001.
The short and long exposures produce identical post averages in each
of 16 matched seeds. Both groups arrive with zero active links. Past
service gains differ and are never reinvested. These comparisons extend
the parity phase only. They do not test progressively longer discounts.

Twelve of sixteen reach two consecutive non-overlapping 20-turn blocks
at or above 95% of direct welfare by post turn 60, three more at 80 and
one at 120. Four would have been right-censored at the original endpoint.
A qualifying pair can be followed by a bad block. The worst 20-turn
difference observed in the 10k panel is −2.0125. Retaining service instead
gives a mean +2.164 [2.150, 2.178] after 100. Value under retention and
damage relative to never served are separate estimands.

### Why these economies converge

**N4.** After removal, no book affects direct-only choices. A buyer with
zero contacts pays 5 for one. With one available contact a sale costs 7,
leaving insufficient effort for another link. With the contact offline
the buyer can pay 1 to keep it and 5 to build. Waiting for the second
link therefore has a geometric tail .65^j after j attempts. From zero,
expected time is 1 + 1/.35 ≈ 3.86 turns per buyer. Across all eight buyers,
the last reaches two after 3–9 turns in the 16 paths. After that, every
link can be protected forever. The 15 possible unordered supplier pairs
are distinct absorbing states for each buyer's contact set. Supply and
transactions continue fluctuating. With all buyers starting from two
links, a never-served economy is already in this regime.

The stationary mean follows directly. Both sources fail with probability
.35². A successful turn yields 18 − 7 − 1 = 10. An unsuccessful one costs
2. Hence E[W] = 10(1−.35²) − 2(.35²) = **8.53**, with fulfillment .8775.
The 100k sample averaged 8.535 and .8777 over full paths. In the 10k
panel there were zero post-20 changes of supplier sets, yet 116 of 128
buyers ended with different contacts from their counterfactual. The process
has many closed classes with equal marginal mean. It does not have a
unique stationary distribution over commercial networks.

**N1.** Base rational policy, positive upkeep. From each link count k,
enumerate availability z and obtain the frozen action. For each outcome
add P(z|k) times the binomial transition probability to the row of a
seven-state matrix P. Propagate π_next = πP and evaluate π times expected
one-turn welfare. Use separate matrices for initial direct, discount,
parity and direct recovery. [Exact recursion](../../outputs/astra/cycle4b/exact.json)
uses floating-point arithmetic under the model's independent draws.

| Turns from removal, 80-turn exposure | W gap | Expected closing links | Total variation between count laws |
|---:|---:|---:|---:|
|1|−13.417|1.008|.970|
|5|−1.172|1.927|.161|
|10|−.156|2.173|.0234|
|20|−.00189|2.211|.00040|
|40|< .000001 in magnitude|2.2115|< .000001|

After either 980 or 9,980 served turns the turn-20 expected gap is
−.00188. Long-run direct W is about 8.646. The base optimizer can rebuild
when two contacts are both unavailable and drop excess links. Its count
does not freeze at two. In eight 5,000-turn replays, buyer contact sets
across the two arms synchronized after 119–203 post turns and stayed
synchronized under common draws. Each served arm still changed buyer
contacts 6,265–6,502 times after turn 120. The average post difference
was −.0044 [−.0063, −.0025]. Identical final values reflect coupling under
the same shocks. Independent worlds would continue to fluctuate. This
result covers the base N1 policy. It does not generalize to every N2/N3 rule.

### C · repeated institutions

Sixty episodes, each 60 discounted, 20 parity and 80 absent turns, after
20 direct turns. Operators cannot use expired six-turn records on return.
Average gap in the first 20 turns of each withdrawal is −1.191
[−1.219, −1.163]. Over all phases from the first withdrawal through
turn 9,620 the gap is +2.023 [2.011, 2.036]. No lifetime loser among
128 histories. The repeated discount is imposed. No actor remembers
previous disruptions when choosing upkeep. Repeated losses reflect
repeated exposure under the same policy. They cannot reveal learning.

### D–F · timing, risk and end effects

Separate full-coverage risk market, no terminal countdown in long paths.
Buyers repeatedly use a 120-turn lookahead. Both policies see the current
state and know the repair and severity laws. One assumes .20 failure
probability after every online turn and one assumes zero. Only the former
in D is calibrated. Neither learns the date of the intervention.

* **Random failures.** Constant .20 for 10k turns. Mean 999.94 outages,
  maximum observed duration 42. The informed advantage is +.285 per
  turn [.278, .292], with +.461 links across all turns. No lifetime
  losses for this contrast.
* **Rising risk.** Failure probability increases linearly from near zero to
  .40 across the calendar. The fixed .20 expectation yields quarterly
  gaps −.165, +.221, +.314 and +.355. The change in returns arises even
  though beliefs never change.
* **Surprise.** No failures for 9,000 turns, a forced outage at 9,001,
  then .05 hazard when online. The .20 policy costs .656 per turn over
  the preceding 100 turns, gains 9.898 [7.755, 12.042] at impact and
  serves 51.6 percentage points more orders at impact. Over the first
  20 turns its gain is +.295. Across the final 1,000 turns the gap is
  −.090. All 128 lose cumulatively relative to continuity, 43 also in
  each last ten-turn block. This is an intentionally overpriced precaution
  under a long calm period. It says little about an actor who knows the
  timing distribution.
* **Terminal sensitivity.** Under matched .20 risk at 160 turns, impose
  the original zero terminal value and shrink lookahead near the end.
  Compared with rolling planning under the same beliefs, final-ten
  closing links drop .280 [−.425, −.134], fulfillment drops 2.34 points
  and W changes −.012 [−.172, .149]. Final-turn links drop .477.
  A terminal measure of autonomy can thus be biased downward. Cycle 3's
  stationary lookup and N4's constant target have no such countdown.

### Distribution, tails and effective information

At 160, 1k and 10k respectively, 0, 1 and 33 of the same 128 N4 buyers
lose cumulatively against never. At 10k five lose cumulatively and in
both closing ten-turn windows. At 100k, 14 of 32 lose, one also in both
windows. These counts do not establish persistent disadvantage in
expectation. In a [diagnostic replay](../../outputs/astra/cycle4b/overlap.csv),
all 12 buyers with identical final contacts had zero welfare difference
after turn 120. Among 39 buyers sharing no final contacts, 13 lost
cumulatively. Among 77 sharing one, 20 lost. Conditional on two fixed
sets with overlap r, each buyer has equal expected W. The paired one-turn
difference has variance 288(.35² − .35^(4−r)). Cumulative differences
can disperse as the square root of time even while per-turn means converge.
This offers a mechanism for individual losses without a systematic penalty.

If the union of active contacts spans U suppliers, conditional probability
of a complete stoppage is .35^U. Network history can change systemic risk
even at identical mean welfare. The 100k removal panel has 1,389 zero-order
turns across 399,600 post turns, including rebuilding, maximum run two.
The 10k panel has 472 across 158,400, longest one. Four long histories
are inadequate for reliable extreme quantiles. For a 1% event per
independent history, 299 seeds give a 95% chance of seeing at least one.
Observing one does not precisely estimate its probability.

Lag-one correlation uses turn-level mean W in the second half of a fixed
phase. For m complete 50-turn batches estimate ESS as m times marginal
variance divided by variance of batch means. Marginal variance uses all
but the last turn. Require at least ten batches. Noise can put estimates
above the nominal count. Mean lag-one correlation is approximately zero
for direct N4, with estimated ESS 5,141 for 4,950 turns. Interpret this as
roughly one observation per turn conditional on the network. For random
risk it is .332 with ESS 2,193 of 5,000. Deterministic cycles, progressive
hazards and surprise mixes are nonstationary. Ignore generic ESS fields
there. Seed count remains 16.

[Power planning](../../outputs/astra/cycle4b/power.csv) uses the observed
paired standard deviation and two-sided noncentral t power at .05, targeting
80% power against zero. Five percent of 8.53 is .4265. The 10k early
and closing estimates suggest seven independent seeds apiece for that
effect. For 1% they suggest 118 and 100. A noisier 1k closing SD of .478
warns against planning from a single favorable window. Use at least 32
fresh blocks for a future 5% primary comparison, and re-estimate precision
before a 1% study. This is planning under a normal approximation, distinct
from proving equivalence. Zero observed N1 closing variance gives no
usable variance estimate. No new confirmatory sample has been launched.

## Population and opportunity scaling

Eight seeds each at 320 turns. One order per buyer, common six non-rival
sources. Give each buyer either all six or three eligible sources via
(j+i) mod 6 < 3. Density 1 versus .5 in the eligibility graph, and
two maintained direct links in both. Sizes count decision makers only.
Never multiply welfare by population weights. Shared auditing costs are
split across buyers, so pre-withdrawal economies of scale are built in.

| Buyers | Early gap, six / three | Final 20 gap, six / three |
|---:|---:|---:|
|8|−1.158 / −1.124|−.009 / −.075|
|32|−1.212 / −1.160|+.012 / −.049|
|128|−1.185 / −1.163|+.007 / −.013|
|512|−1.206 / −1.209|+.008 / +.006|

All eight closing paired margin intervals clear the negative 5% boundary.
Restricting reach at 512 reduces full-path fulfillment by 1.745 percentage
points [1.324, 2.166]. Changing from 8 to 512 at full reach changes the
early gap by −.048 [−.346, .250]. Population scaling here expands demand
only. These tests cannot identify competitive congestion or general equilibrium.

**Common-shock control.** Replicate independent neighborhoods of eight buyers
and six suppliers each, with their own operators, preserving per-person
reach and overhead. Each of eight blocks nests 1, 4, 16 or 64 neighborhoods.
Only the first is shared with the pooled arm. Additional streams are indexed
separately. The 512-buyer closing gap is −.005 and early gap −1.178.
Compute the within-history population SD of mean turn W over turns 121–320,
then average the eight SDs. With all buyers drawing on the same six suppliers,
it falls from 2.155 to 1.890, 1.801 and 1.774. With independent neighborhoods
it falls from 2.155 to 1.059, .532 and .260. The latter is close to the
inverse square root of the group count. Diversification depends on independent
sources. Enlarging a single demand pool preserves substantial common risk.
See [pooled](../../outputs/astra/cycle4b/pooled.csv) and
[replicated](../../outputs/astra/cycle4b/groups.csv) summaries.

## M1 compute and operational limits

Apple M1, 16 GiB, Node 18.20.8, one nice +12 worker. Each job advances
**both** paths. Elapsed time includes worker startup and policy compilation.
Peak resident memory is the worker high-water mark, excluding the monitor.
Two runs per cell. Background applications and scheduling affect small jobs.

| Buyers | Turns | Seconds per pair | Peak MiB range |
|---:|---:|---:|---:|
|8|160|.084–.197|49.1–49.2|
|8|1,000|.114–.131|54.1–54.8|
|8|10,000|.270–.281|58.5–59.3|
|8|100,000|1.467–1.530|58.5–58.6|
|32|160 / 1,000|.099–.284 / .172–.203|51.3–58.3|
|128|160 / 1,000|.153 / .379–.470|56.3–57.6|
|512|160 / 1,000|.336–.515 / 1.691–1.969|69.0–72.1|

[Raw timing summaries](../../outputs/astra/cycle4b/bench.csv). The 276-job
panel spent 85.25 s inside workers, peak 73.91 MiB. The four additional
100k jobs averaged 1.72 s each. With 15% pauses and a further 2× allowance
for ordinary use, budget roughly 7,000 eight-buyer 100k pairs per eight
awake hours, 21,000 per day. Linear extrapolation from 512 × 1k gives
roughly 60–70 such large pairs per eight hours with the same allowance.
No 512 × 100k cell or sustained thermal test was run. Sleep suspends work.
The machine already had elevated pressure and about 11.7 GB swap used
at entry. No overnight queue or model process was started.

See [reproduction and safeguards](temporal_runner.md) and
[proposed extensions](temporal_extensions.md).
