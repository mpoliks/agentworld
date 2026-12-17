# The economic reproduction of alternatives · Cycle 5B

17 December 2026 · [Frozen decision sheet](cycle5b_freeze.md) cceec4d ·
[Separate exploratory resource screen](cycle5b_screen.md) ·
[Tables](../../outputs/astra/cycle5b) · [Reproduce](cycle5b_replay.md)

**Direction replicated. Material size unresolved.** In this model, rotating
credentials can broaden knowledge while widening the productivity gap between
the two best suppliers. The effect is smaller in the new primary sample.
A broader portfolio can also leave some buyers without a timely, affordable
fallback. Brokerage is unnecessary for this result.

## Primary test

Recomputed directly from the eight archived pilot seed rows. Rotation minus
ordinary removal gave G .23251 → .27434, Δ +.04183 [.01482, .06883].
D .45234 → .36608, K .27662 → .42696 and lifetime W 9542.42 → 9384.17.
The [power calculation](../../outputs/astra/cycle5b/power.json) gives paired
SD .03230. Against zero, 96 fresh seeds have 85.1% power for .02 under
twice this SD, 51.7% at three times. The chosen design was not powered to
prove a lower bound above .02 when the true effect is close to .02.

The unchanged Cycle 5 worker ran all 96 fresh seed pairs for 10,000 turns.
Knowledge increases .04 of the remaining gap on use and loses .005 of
its stock on nonuse. The intervention replaces two credentials with a
random pair every 100 turns after recovery. Draws can overlap. Eight
buyers each have one order opportunity and six common non-rival suppliers.
The only independent unit is the origin. Figures below use the last
100 turns, covering one complete rotation, except welfare over the whole
path. Intervals are paired t 95%. This is branch-frozen internal validation.
No shared main-merged confirmation or interim outcome review.

| Measure | Fixed after removal | Rotation | Difference [95%] |
|---|---:|---:|---:|
| Closest-substitute effort G |.23473|.24829|+.01356 [.00653, .02060]|
| Mean absolute pair difference D |.45282|.36245|−.09037 [−.09381, −.08693]|
| Mean knowledge K across six |.27323|.42956|+.15633 [.15395, .15870]|
| W per buyer-turn |9.32265|9.12601|−.19664 [−.20093, −.19235]|
| Lifetime W per buyer |93,226.46|91,260.07|−1,966.39 [−2,009.31, −1,923.47]|

G increased in 58/96 histories. The interval excludes zero but includes
+.02, so neither material increase nor equivalence is established.
All three secondary changes cleared their prespecified margins and
had consistent signs on all 96 seeds. Rotation cost an extra 653.12
credential effort and 26.17 learning effort per buyer over the path.
Other differences include selection, use of lower-skill partners and
realized supply. Do not assign the whole loss to setup.

The first eight matched origins continued to 100,000 turns using the same
indexed shocks. Last-cycle G difference +.03104 [.00420, .05787], compared
with +.00576 in these same eight at 10k. The within-origin change +.02528
[−.00610, .05665] cannot distinguish an increasing effect from fluctuations.
D, K and per-turn welfare differences at 100k were −.07328, +.14168 and
−.20574. No claim of monotonicity or a permanent limit. See
[all paired contrasts](../../outputs/astra/cycle5b/replication.csv).

## Accessibility under finite resources

Exploratory only. Twelve other origins × 43 policies, one-factor variations
and selected interactions. Eight buyers per economy, no population scaling.
Start from the original history through turn 250 and run 1,000 more turns.
The first forced rotation is now turn 251. Sensitivity settings apply only
after the fork. The inherited starting state includes forgetting even in
the subsequent no-loss case. The always-direct, random and matched-network
controls inherit their own corresponding histories.

The screen adds an allowance of 12 effort, replenished by .12 per turn
up to 12, for installations, training and preservation. Ordinary production
and direct link upkeep retain the separate 10-unit effort budget. A buyer
can decline or fail to fund a new set and continue with old links. Knowledge
acquisition can fail for lack of resources even when an order is delivered.
Imposed replacements can be installed in parallel if funded. Emergency
reconstruction instead has a single preparation slot per turn. Time pressure
is measured by a contingent replacement audit, without imposing missed
sales or permanent exclusion on the observed path.

At five prespecified dates per seed, withdraw the buyer's most skilled
currently credentialed source. For each of the five remaining sources
compute effort R and preparation time T to reach K≥.60 (production effort
≤3.40). Missing credentials require 5 effort and one turn. Training to
target follows the same learning rule, one paid session per turn, costing
.25 plus acquisition cost times increment. R is the sum under this recipe,
without forgone sales. Technical reachability, current credential, cash
and deadline are recorded separately. A measures any affordable option
before applying the deadline. N counts alternatives affordable now and
ready within 12 turns, including onboarding. Each is priced separately,
so N is a menu, not a simultaneous funding commitment. The reserve is
fixed during the emergency audit. Unavailable funding now does not imply
permanent infeasibility.

| Setting | A | Mean N | At least one viable | Ready now | Mean minimum R | Mean minimum T |
|---|---:|---:|---:|---:|---:|---:|
| Keep two |100%|1.00|100%|98.75%|.005|.021|
| Rotate two |92.5%|1.94|92.5%|5.42%|2.447|2.437|
| Rotate two, unlimited reserve |100%|2.25|100%|5.42%|2.447|2.437|
| Rotate three |96.0%|1.93|95.6%|46.04%|.982|1.225|
| Faster loss (.02) |90.4%|.26|26.0%|0%|4.102|12.169|

Minima are across technically reachable alternatives, independently for R
and T, before financial screening. Ready now requires an existing credential
and target knowledge. Counts cover 480 repeated buyer-date checks per
condition, clustered in 12 seeds. Rotation raises N by .944 [.813, 1.075]
but lowers coverage by 7.5 percentage points [−9.42, −5.58]. Of those 480
rotation checks, 36 have no viable option. This is not a permanent class
of 36 people. A supplier below threshold can still produce.

At 0, 3, 6, 12 and 24 turns, rotation coverage is 5.4%, 69.2%, 80%,
92.5% and 92.5%. Extra time cannot purchase the remaining options under
this fixed emergency reserve. With faster forgetting, moving the deadline
from 12 to 24 raises coverage from 26.0% to 90.4%. Cross-check
[deadline curves](../../outputs/astra/cycle5b/deadlines.csv).

### Ranked alternatives under rotation

Rank after removing the strongest credentialed supplier, descending K.
A noncredentialed supplier can outrank the principal. G instead compares
the top two by K regardless of credentials. This explains why G alone
cannot measure the operational risk of losing a supplier.

| Remaining rank | Mean K | Mean R | Mean T | Already credentialed | Viable |
|---:|---:|---:|---:|---:|---:|
|1|.662|4.481|2.47|19.0%|91.7%|
|2|.463|4.919|8.18|41.0%|70.8%|
|3|.327|7.260|13.83|22.9%|29.8%|
|4|.190|9.028|18.53|11.9%|2.1%|
|5|.074|10.277|22.03|5.2%|0%|

[Rank statistics](../../outputs/astra/cycle5b/ranks.csv) include all six
before removal and all five after, with quantiles. [Joint frequencies](../../outputs/astra/cycle5b/joint.csv)
preserve every observed R (rounded to .01) and T combination after exit.
Unreachable options use NA. See [policy means](../../outputs/astra/cycle5b/screen.csv)
and [paired contrasts](../../outputs/astra/cycle5b/screen_pairs.csv).

## Mechanisms and negative controls

* **Practice without displacement.** Rehearse one outside pair per turn
  in an extra paid slot with ample resources. The representative replay
  verifies exactly the same incumbent sellers as fixed trading. Mean K
  rises from .274 to .758. G falls .072 [−.079, −.065] and N rises from
  1 to 5. Per-turn W falls .255. This is a costly technology of training
  without an extra sale. Together with the frozen-learning arms it shows
  why acquiring knowledge and reallocating orders need separate tests.
  When acquisition is off but decay remains, rotating lowers G to .014
  as K falls to .008. That convergence is loss of skill.
* **Preservation and transfer.** Without forgetting or with free preservation,
  rotation produces G near zero and N 4.59. Paid protection at .005 per
  unit leaves N 4.27. At .05 per unit the reserve can prevent rotation
  and N falls to 1. Fully transferable knowledge copies the best skill to
  all suppliers, an optimistic limiting case. G vanishes and N averages
  4.68. The remaining constraint is credential finance.
* **Order selection.** Blind choice reduces rotation G to .104 from .260
  and raises N to 2.38. Slower learning (.01) yields only 9% coverage.
  Faster learning (.10) restores full coverage. Higher training cost (8)
  leaves 81.5% covered. These are sensitivity tests under stipulated costs.
* **Voluntary expansion.** Adding a third link is chosen if the expected
  twenty-turn reach gain exceeds 25 effort. In this rule, 20 × 10 × .65
  × [(1−p) .35² + p .35] crosses 25 near p=.307. At 0 and .20 buyers
  keep two, at .40 and .80 they add a third, matching forced addition.
  This is a decision threshold in a heuristic, not discovered preferences.
  N rises .842 [.784, .899]. Last-window W changes +.028 [−.041, .097].
  Comparisons of periods 25, 100 and 250 can alias different phases in
  the final 100 turns. Whole-path W is included in the tables.
* **Institutional origin.** Rotation under never-served history yields
  N 1.938 versus 1.944 after service, difference .006 [−.008, .021].
  Random and matched rewiring yield 1.933 and 1.94. Fixed after removal
  versus never gives G +.00073 [−.01457, .01604]. There is little evidence
  for a special brokerage legacy here. Rotation reduces late supplier
  order-share concentration by .028 [−.056, −.001] versus fixed, an
  exploratory result amid many comparisons. No strategic operator,
  intergenerational transmission or externally imposed incapacity was added.

## Limits for interpretation

The primary identifies an effect of **imposed replacement** under specific
use and forgetting laws. A third route or extra practice can have different
effects. The new screen probes a fixed emergency technology with a chosen
performance threshold. It is not a simulation of equilibrium after a common
supplier failure. The screen's secondary intervals are pointwise and share
seed blocks. Reserve income, the training recipe and information about skill
are assumptions. Thresholds should be varied before external generalization.
