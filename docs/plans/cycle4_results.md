# After the Broker · Cycle 4

**Internal held-out evidence for review.** [Design](cycle4_design.md) at
7ccee72, [decision sheet](cycle4_freeze.md) at 37bcbfa, then all 48 seeds.
No change to the [Cycle 3 negative result](passive_results.md). No model
inference. The two panels answer different questions. Only the first solves
an optimization problem. All intervals below are paired seed bootstrap
95% intervals, 20,000 draws, pointwise. Buyers share shocks.

## Can informed buyers choose exposure?

Yes, under these prices and risks. At 5% failure probability per online
turn, the calibrated neutral buyer chooses the same realized actions as
the continuity buyer. Their expected lifetime material welfare forecasts
are 1483.14 and 1676.91 respectively. Even a correct forecast need not buy
insurance. Compared with requiring one protected route, informed discretion
delivers +49.02 [42.04, 56.14] realized welfare per buyer over 120 turns
(exact expected gain 51.75), with −0.752 [−0.779, −0.727] online links
and −46.34 [−50.28, −42.45] percentage points of fulfillment at failure onset.
This meets the frozen reliance criterion.

At 20% hazard, calibration adds 0.411 [0.388, 0.435] online links and
38.57 [33.56, 43.71] realized welfare against continuity. Anticipation
can change behavior. A universal penalty for optimization fails here.
Buyers maximize discounted private utility, so neither correct beliefs
nor private optimality guarantees maximum undiscounted social welfare.

| Policy at 5% | Forecast W | True expected W | Realized W | Onset served % | Online links |
|---|---:|---:|---:|---:|---:|
| Informed neutral, 120 or 12 turns |1483.1|1483.1|1483.3|22.7|0.40|
| Reserve |1431.4|1431.4|1434.3|69.0|1.15|
| Concave |1442.1|1442.1|1444.6|66.4|1.10|
| Alarm, believes 40% |1211.0|1437.2|1438.5|79.7|1.68|
| Two turns |1425.7|1425.7|1425.5|12.7|0.21|
| Discount .70 |1427.8|1427.8|1426.8|13.0|0.22|
| Discount .99 |1485.5|1485.5|1485.3|24.7|0.46|
| Optimistic repair and setup |1571.7|1425.7|1425.5|12.7|0.21|
| Pessimistic repair and setup |1371.7|1487.1|1486.6|27.8|0.53|

The empirical welfare/onset frontier at 5% comprises pessimistic, concave
and alarm policies. At 20% it comprises alarm and concave. This is a
finite menu and sample ranking. It cannot establish that erroneous beliefs
are preferable. Without failures, compulsory reserve costs 120 lifetime W
versus no online investment. At 5% it cuts the gap against its own
uninterrupted path from 193.77 (informed) to 122.79, but paying for it
reduces lifetime welfare. Informed buyers see 5.13 and 12.33 outages at
5% and 20%, spending 27.45 and 46.38 on outage setup. Loss in the first
up to three restored turns totals 0 and −11.56 respectively. Negative
values mean savings against the same policy with uninterrupted service,
possible because outages leave acquired links in place.

### When does redundancy pay?

The [grid](../../outputs/astra/cycle4/grid.csv) evaluates each policy by
propagating exact transition probabilities. Solve backwards over (service
state, link count, observed availability), maximizing current utility plus
discounted continuation under beliefs. Unprotected links independently
survive with probability .85. A direct sale protects its link. Renewing
another costs one. A new link costs 5 online or 3/8 during an outage.
With k links the chance of any live direct partner is 1−.35^k. A link's
marginal reach falls with k. Outages can also make later investment cheaper.
Re-evaluate chosen actions under actual transitions for welfare and cash.
Risk aversion applies to each turn's cash via −exp(−.18 cash).

| Hazard grid where decision holds, inclusive | Neutral | Concave |
|---|---:|---:|
| Build from zero, online supplier available, 120 turns left |16–100%|3–100%|
| Protect any of two links, direct option live, 120 turns left |100% only|8–65%|
| Reserve beats no online investment in private discounted objective |57–100%|4–100%|
| Same comparison in expected material welfare |23–77%|7–100%|

One-point spacing. The latter rows compare constraints with optimal behavior
inside each constraint. Neither defines an unrestricted optimum. Both allow
rebuilding during outages. Avoid a single universal break-even probability.

### Who loses?

Paired lifetime W quantiles (10/50/90) for informed versus reserve at 5%
are +1.3/+51/+92.7. Of 384 buyer-seeds, 37 lose, 34 in economies gaining
on average, five of those also lose in each final ten-turn block. At 20%
versus continuity the quantiles are −13/+37.5/+93, with 68 losses inside
winning economies, ten persistent by this definition. These are realized
paths of ex ante symmetric buyers. There is no evidence here of a permanent
losing class. Individual records and two-window differences are in
[holdout](../../outputs/astra/cycle4/holdout/).

## N4 · replaceability and the cost of using a record

Standard interface. Welfare per potential order net of real effort. Last
column is common overhead per buyer across turns 101–160, already deducted.
Individual search and setup are additional costs included in W.

| After intervention | 101–120 | 141–160 | Overhead |
|---|---:|---:|---:|
| Never served |8.469|8.681|0|
| Both retained or identical clone |10.693|10.727|15|
| Lose A or lose B |10.554|10.611|7.5|
| Fresh competitor replaces A |10.612|10.716|15|
| All removed, direct rebuilding |7.281|8.681|0|
| Publish only |7.659|8.605|0.75|
| Buyer search |10.223|10.312|0.75|
| Open matcher |10.678|10.739|15.75|
| Reconstruct by quorum |9.991|10.739|16.50|

Normalize all contrasts by late never-served welfare. Single-removal
differences from retention fit ±5% in both windows. A gives −1.60%
[−3.32, −0.15] then −1.33% [−2.78, −0.01]. B gives −1.60%
[−2.66, −0.54] then −1.33% [−3.05, 0.12]. Equal means mask different
late outcomes on 21 seeds. Operators independently audit each supplier
with probability .18 per turn, retain six turns of active records and
overlap on 2.74 suppliers on average. Competition is random allocation
among viable offers, without pricing strategy or capacity constraints.
The entrant starts empty. The clone inherits A's record and shock stream.

**Reject functional indispensability.** Removing both costs 13.69%
[12.63, 14.74] early against never served. The late difference is 0.00%
[−0.96, 1.00], despite a 23.57% late gap against retention. Keeping an
effective service creates ongoing value. Its absence need not leave an
economy worse off than if it had never existed. All 384 lifetime buyer
differences versus never are positive after removal (10/50/90 of
+269/+327/+390), yet 44 lose in both late windows.

Publication adds 4.36% [3.62, 5.11] early over removal. It cuts setup
from 10 to 4 per buyer. Self-search adds another 29.53% [28.19, 30.92].
Late self-search versus never ranges from −14.83% [−15.96, −13.72]
with fragmentation to +18.78% [17.37, 20.26] standard and +24.85%
[23.31, 26.46] lean. Standard minus fragmented is +33.61% [32.55, 34.71].
These are sensitivity tests of stipulated costs. A fragmented buyer
also keeps searching under a fixed rule even when direct rebuilding
would do better. The result cannot establish an unavoidable technical barrier.

Publication copies ever-audited IDs, without relationships. Standard
publication costs one per ID, validation two per new link, each local
probe .45, including misses. Fragmentation adds two to publication per
ID, validation and successful local handling, tightening the ten-unit
budget. Lean costs .125, .5 and .1 respectively. Each private operator
costs one shift per turn. Shared matching costs two standard shifts,
four fragmented or half a lean shift. Collective costs are socialized
outside buyer effort budgets. Four affirmative reach-benefit votes trigger
construction for eight standard units and operation next turn. All 48
standard seeds form it. This models voluntary initiation with pooled
costs, without bargaining, free riding or endogenous code maintenance.
The open matcher uses a static shared list and live availability checks.
These effort prices are model assumptions, without empirical calibration.

N4 uses the continuity policy's online link target as a heuristic, then
targets two links when access ends. Direct recovery is facilitated by
this rule, non-rival supply and affordable rebuilding. The separate
anticipation panel has perfect directory coverage. Neither identifies
strategic capture or real-world dependency. Next test buyer choice among
search, reconstruction and exit with measured work budgets. Keep N5/N6
at specification stage.

## Reproduce from repository root

Use Node 18.20.8 and the project Python environment with pandas and NumPy.
Use fresh directories. Compressed byte hashes can depend on runtime.
Pilot and holdout manifests identify the historical producing commits.

```sh
s=scripts/astra/cycle4
tmp=$(mktemp -d)
node "$s/test.mjs"
node "$s/batch.mjs" "$tmp/pilot"
node "$s/holdout.mjs" "$tmp/run"
python "$s/analysis.py" "$tmp/run" "$tmp/results"
python "$s/compare.py" "$tmp/run" "$tmp/results"
node "$s/grid.mjs" > "$tmp/grid.csv"
```

[Paired intervals](../../outputs/astra/cycle4/holdout/paired.csv) use
choice minus reference except lost and recovery_loss which measure
uninterrupted minus observed. Onset delivery pools events within the seed
bootstrap. Frontier flags retain all tied policy names at a coordinate.
Raw event streams stay local.

## Portable demonstration

With the original checked archive, run from the project root

```sh
node scripts/astra/cycle4/pack.mjs .agentworld/astra/cycle4/holdout After-the-Broker.html
```

Copy just the generated HTML file to another computer and open in a
modern browser with JavaScript enabled. The builder checks the recorded
archive digest and reproduces all eleven standard N4 trajectories for
82001 before embedding them. Use the original Node runtime for matching
gzip hashes. Keep the generated recording outside Git.

Recorded mode plays one held-out seed. Scrub across 100–103 for the
immediate withdrawal shock and inspect the closing links versus turn
welfare. Compare removal with retention and with never served. Live risk
and What if run the study code in the browser, starting at illustrative
seed 90001. Changes recompute paired histories from turn one. Only Live
risk solves the risk model. In What if, risk affects the upkeep heuristic
while the user sets intervention timing. For a single-mechanism comparison
against retention use zero expected risk and neutral discretion.
