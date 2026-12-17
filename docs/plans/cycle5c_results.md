# Cycle 5C · The collective reproduction of autonomy

17 December 2026 · [Protocol](cycle5c_protocol.md) · [Tables](../../outputs/astra/cycle5c) · [Source](../../scripts/astra/cycle5c)

## What reproduced

Before designing the new study, replayed the twelve 5B screen seeds 99201–12
and compared both arms to their saved objects, including every probe. All
matched. A dynamic program over served buyer subsets and a separate exhaustive
Hall calculation agreed for every graph (ce5e1ba). Each cell below is the
number of reservations across 480 buyer dates. There are only 12 histories.

| Slots per supplier | Fixed | Rotating | Fixed dates with a shortfall out of 60 |
|---:|---:|---:|---:|
|2|415 (86.46%)|444 (92.50%)|40|
|3|460 (95.83%)|444 (92.50%)|10|
|4|470 (97.92%)|444 (92.50%)|5|
|8|480 (100%)|444 (92.50%)|0|

Every fixed buyer had a fallback. With rotation the 36 missing opportunities
already failed individual viability. These are simultaneous commitments
at the deadline. The positions are reserved throughout the drill.

## Prospective internal replication

Protocol 39346dd was pushed before fresh generation. This is branch-frozen
internal evidence pending collaborator review. The shared protocol was
never merged into main. All 320 seeds completed, no exclusions. Each
contributed one matched average over five dates and eight buyers. Primary
intervals are paired t with 319 degrees of freedom and Bonferroni adjustment
for three endpoints (98.333% marginal, at least 95% family under t assumptions).
All three crossed the prespecified materiality thresholds.

| Outcome | Percentage points | Adjusted interval |
|---|---:|---:|
|Fixed individual minus joint, two slots|13.67|12.31 to 15.03|
|Rotation minus fixed joint, two|+6.29|+4.83 to +7.75|
|Rotation minus fixed joint, three|−4.10|−5.09 to −3.11|

| Slots | Fixed maximum % | Rotating maximum % |
|---:|---:|---:|
|1|56.29|69.11|
|2|86.33|92.62|
|3|97.07|92.97|
|4|99.49|92.98|
|8|100|92.98|

At two slots all eight could be accommodated on 23.44% of fixed dates
and 77.81% of rotating dates. Twelve slots exist for eight buyers. The
shortfall follows from who can reach them. Rotation enlarges some menus
while eliminating all timely options for 7.02% of buyer dates. With
abundant capacity this second effect dominates. The experiment measures
an error in summing plans. No agent reports a belief about system resilience.

### What gets counted

The unchanged [5B screen](../../scripts/astra/cycle5b/screen/job.mjs)
generates the passive history, 250 turns through the original transition
then 1,000 turns of fixed links or budget-constrained rotation every 100.
Each buyer maintains two credentials. Unused knowledge decays by .005,
used knowledge gains .04 of the remaining gap when affordable. At each
probe remove that buyer's strongest linked supplier only. A new credential
takes one turn and five units with one step of decay. Each practice takes
one turn and costs .25 plus half the gain. Require proficiency .6 by the
deadline and sufficient current reserve. There is no random downtime in
this audit. Probe outcomes do not alter the underlying path.

Let E_i be the remaining menu. I counts nonempty menus divided by N.
For supplier subsets S the deficiency is the maximum of
`#{i : E_i ⊆ S} − sum(c_j for j in S)`, including the empty set.
Those buyers must fit inside S. Replicate each supplier into slots and
apply Hall's theorem to obtain equality. Thus M = 1 − deficiency/N.
Every computed maximum was checked by augmenting paths and all 64 cuts.
Empty menus count in the deficiency. I−M isolates additional congestion.
At c≥N, M=I identically. Realized reservations A may fall below M, readiness
below A and output below the share ready by the deadline.

## Where the result breaks

Secondary comparisons are descriptive. See blocks.csv for all 80 cells
and pointwise paired 95% intervals. Differences are rotating minus fixed.
At two slots and default decay the advantage changes to −16.72, −6.27 and
−6.95 points at deadlines 3, 6 and 24. With .001 decay it is +12.64 at
two and +2.02 at three. With .02 it is −29.00 and −32.88. For never-served
origins the differences are +12.73 and −0.41. No universal crossover.

At c=2 pooling four independent neighborhoods by supplier label gives
97.81% fixed vs 92.98% rotating. At sixteen neighborhoods these are 100%
and 92.98%. Each label receives k times its old slots, the same aggregate
as in k isolated districts. The units are 80 or 20 independent groups.
These comparisons assume frictionless access across equivalent providers.
They identify an emergency pooling effect. A growing, interacting market
with endogenous supplier entry remains an open test.

| Allocation at c=2 | Fixed % | Rotating % |
|---|---:|---:|
|Maximum cardinality|86.33|92.62|
|Independent first choice|86.33|81.88|
|Arrival order with retries|86.33|89.67|
|Price priority|86.33|89.18|
|Cooperative|86.33|92.45|
|Minimum priority|86.33|92.62|
|Fund one extra slot and match|95.90|92.93|

Buyers rank by time, bill, then label. Indexed lotteries break arrival ties.
The auction sorts all offers by remaining reserve after reconstruction
divided by 1+time, charging the winning bid once. Transfers are reported
separately. This is a scripted bid rule. Cooperation prioritizes scarce
menus then less demanded suppliers. Minimum priority augments from buyers
with fewest earlier reservations then fewest options. Investment adds at
the greatest excess of first choices over slots. The last row changes
resources. The ceiling optimizes count alone.

We charge .02 per disclosed signal or request, .002 per counted operation
(edge or admission checks, auction comparisons, investment scans) and 24 per
additional slot. The center collects every viable edge and six capacities.
Priority also collects service histories. These are illustrative tariffs,
excluding common local search and some sorting overhead. At c=2 the center
costs .040/.059 per buyer vs .022/.020 for independent proposals. These
charges enter material accounts outside the private reconstruction budget.
No decision maker learns future shocks. In blocks.csv Bill includes capital,
Fees are transfers, T codes missing reservations as deadline+1 and R is the
reserved rebuild expenditure averaged over everyone including zeros.

### A minimum has to specify a time window

In floor.csv we checked the exact ex post bound for at least one reservation
in five probes by enumerating buyer subsets against supplier-date slots.
It was eight in every history. Causal minimum priority reached eight in all
320 fixed histories versus 303 for ordinary maximum matching. Both reached
eight in every rotating history. This does not guarantee simultaneous access.

For a binding guarantee at each date, fund one slot on a viable route per
unmatched eligible buyer and rematch. Each extra slot can close at most
one unit of deficiency. This achieves the minimum possible expansion,
averaging 1.094 fixed or .029 rotating slots per date. Both matching passes
are billed. With instantaneous expansion at 24 and no other queues, fixed
loss falls from 16.48 to 3.39 per buyer per drill. This guarantee cannot
create missing knowledge or overcome other bottlenecks.

## Exploratory resource and disruption drills

The first 64 matched histories were reused. Five probes each, no new
independent sample. Recovery.csv gives per-buyer means, within-history
extremes and paired loss intervals against the named benchmark. Readiness
day 0 means no work, day 13 means censored at 12. First production is
separate. One order per day is possible including the day work finishes.
Lost output costs ten per missed order against a full-service target.
Add actual credential costs, training, coordination and investment. Practice
bills are spread evenly across required sessions. No double counting
auction transfers. A reserved buyer keeps the slot even when delayed.

| Rotation, single constraint | Ready by 12 % | Orders delivered % |
|---|---:|---:|
|No shared limit|93.28|81.91|
|Two slots|92.85|75.68|
|One training session per turn|81.60|70.96|
|One credential per turn|91.68|71.14|
|One serial reconstruction lane|67.07|46.66|
|One computation clearance per turn|86.41|49.16|
|Four physical inputs per turn|93.28|48.52|
|All limits including two slots|47.54|22.34|

Standalone resource arms use eight supplier slots unless specified. The
lane admits one unfinished job in priority order each day. Credential
installation precedes practice. Computation adds a separate clearance day.
Thus the compute comparison includes both processing time and queuing.
Inputs use a fresh daily lottery. Other queues use assignment order.
The seven allocation rules were also crossed with all constraints.
A throughput-optimizing scheduler could beat the cardinality matcher.

Separate shocks retain principal links, starting with two slots. Compare
all routes, S0 absent, S0 and S1 absent vs S0 and S2 (equal capacity),
paired regional failures vs independent outages at marginal probability
1/3, and a common compute blackout through day five followed by clearance.
Clustered outages increased mean loss relative to independent outages by
4.64 fixed and 3.73 rotating. Their expected capacities match, realized
totals vary. The institution arm closes the entire new credential service,
honoring existing links. This limited proxy had zero fixed loss effect and
added 3.81 rotating. The original passive intermediary is already absent
on these paths. No inference about destroying all private records follows.

## Repeated exposure and incidence

Continue each default path for 10,000 ordinary turns, one drill halfway
through every 100-turn cycle. The 100 drills per history share learning,
link budgets and exogenous tapes. They sample one phase of rotation only.
Disruptions are temporary overlays. No depleted post-crisis balances,
permanent damage or practice gains enter ordinary trade. Declining capacity
4→3→2→1 in 25-event blocks raises mean losses by 8.84 fixed and 7.14
rotating against alternating 2/3 with identical total supply. This comparison
also varies dispersion.

For five-drill leases, use the previous five unprotected first-choice
denials to forecast avoided output loss net of rebuilding. Private buyers
buy a dedicated portable slot if their own forecast exceeds price. Pools
buy up to one additional slot per supplier using its first denied claim
per drill. They split capital equally. Both track the same uninsured shadow
path, with .16 or .80 monitoring cost per review. There is no initial
information and no borrowing limit on this separate investment account.
These are empirical best responses under a persistence belief. The products
differ in portability and quantity. This cannot identify governance alone.

| Mean loss per buyer per drill | Fixed | Rotating |
|---|---:|---:|
|Uninsured|14.83|30.64|
|Private 24|2.15|22.26|
|Pool 24|3.52|27.24|
|Private 180|7.60|31.10|
|Pool 180|6.59|32.35|

At 620 nobody invests, leaving only monitoring costs. At 180 pooled fixed
loss falls by 8.24 [6.73, 9.75] against uninsured, while 66.99% of buyers
lose over their own 100-drill averages. Equal levies extend beyond those
who face congestion. Worst participant mean loss averaged over histories
falls from 36.37 to 11.44. The hurt/helped fractions describe participants,
never independent tests. Price, incidence and the product design matter.
Next vary failure phase, price a common reserve product identically, compare
equal capital budgets and make drill bills affect subsequent choices.

## Rebuild locally

Python 3.12 with repository environment and SciPy, Node 18.20.8. Use a
fresh ignored directory. On Mac the runners use one nice-12 worker, 64 MiB
old heap, critical pressure, memory, disk, RSS and timeout checks. Create
STOP in a job directory to stop. Resume with identical command and inputs.
Do not change the root of upstream data on resume. The fingerprints cover
source and plan, not input history bytes. Raw checkpoints remain local.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
s=scripts/astra/cycle5c
py=.venv/bin/python
export C5C_ROOT=$(mktemp -d .agentworld/c5c.XXXXXX)
d=$C5C_ROOT
mkdir "$d/tables"
screen=scripts/astra/cycle5b/screen/run.py
$py $screen "$d/replay" $s/replay.json
$py $s/reproduce.py "$d" "$d/tables/old.csv"
node $s/check.mjs
$py $screen "$d/bench" $s/bench.json
$py $s/run.py "$d/preflight" $s/preflight.json
$py $screen "$d/fresh" $s/fresh.json
$py $s/run.py "$d/analysis" $s/analyze.json
$py $s/report.py "$d" "$d/tables"
$py $s/extended/run.py "$d/testlong" $s/extended/bench.json
$py $s/extended/run.py "$d/long" $s/extended/fresh.json
$py $s/extended/report.py "$d/long" "$d/tables"
node --max-old-space-size=64 $s/floor.mjs "$d/fresh" 320 "$d/tables/floor.csv"
node $s/pack.mjs "$d/replay" "$d/Collective-Autonomy.html"
```

Measured summed worker elapsed seconds (excluding pauses) were 177.37
generation, 19.45 allocation and 33.00 continuation. Peak reported worker
RSS was 74.42, 78.77 and 70.03 MiB. Two excluded continuations took .629
and .526 seconds. The portable viewer embeds only the old exploratory
probe inputs and runs the same recovery code locally. All interactive
allocations and costs are hypothetical.
