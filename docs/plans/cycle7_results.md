**Scripted simulations — no LLM decisions**

A programmed rule cast every buyer vote. The rise from 23 to 144 funded
economies out of 192 follows from that rule when expected mobility changes.
Whether language models would cast similar votes remains an open question.

# Cycle 7 · The temporality of solidarity

[Derivation](cycle7_design.md) · [Decision sheet](cycle7_protocol.md) ·
[Tables](../../outputs/astra/cycle7) · [Source](../../scripts/astra/cycle7)

An individually secure participant can rationally buy protection against
a future change of position. Here **expected mobility drives the vote and
realized mobility distributes the benefits**. Neither an intrinsic preference
for solidarity nor an intermediary with objectives enters the decision.

## Starting audit

At bf987a0 reconstructed load directly from each archived C6 route list and
checked all person records and recomputed ballots. Exactly 558 exposed
participants approved, 978 safe participants rejected. The informed share
558/1536 = 36.328125% is the exposure share. For 0 through 8 yes votes
the histogram is 46, 0, 0, 80, 39, 7, 14, 5, 1. Thus the original 27
acceptances followed entirely from initial positions. Anonymous break-even
is 5 × 108 × p / 8 = 180/8, hence p = 1/3. At the exact JS tie the value
rounds to 22.499999999999996. The C6 share field rejects and the binding
vote accepts within tolerance. The .75 default is unaffected. No old file
was changed. C7 consistently accepts within 1e−10.

## Frozen internal evidence

Pilot 59dce24, branch freeze 82ed0e4 pushed before generation, results
94c604c. All seeds 112001–112192 completed. Each contributes one paired
history average. Branch-frozen internal validation pending review. Intervals
are paired t, 191 df, Bonferroni-adjusted for three two-sided comparisons.
All clear the prespecified materiality thresholds.

| Outcome | Estimate in pp | Adjusted interval | Minimum |
|---|---:|---:|---:|
| Funded share, correctly anticipated .25 minus permanent | +63.02 | 54.58 to 71.46 | 12.5 |
| Unbroken coverage from inception, homogeneous minus mixed | +41.67 | 33.05 to 50.28 | 12.5 |
| Post-stop coverage, learners minus immediately informed | +14.22 | 10.43 to 18.01 | 7.5 |

The first result is predicted by a decision threshold. Its uncertainty
comes from sampling the distribution of network loads. The second mixes
different beliefs and preferences. The third compares histories with
different pre-stop learning too. All remaining comparisons are exploratory.

## Counterfactuals and individual incidence

Same 192 origins, 100 emergency epochs, ordinarily 20 ballots. Funded share
averages all epochs. Hurt means strictly negative cumulative personal
difference relative to the same unprotected lotteries. Worst averages the
within-history minimum gain per epoch.

| Actual and perceived reassignment | Funded % | Mean gain | Worst | Hurt % |
|---|---:|---:|---:|---:|
| Permanent, known | 11.98 | 1.08 | −.52 | 2.93 |
| .25, unaware | 11.98 | 1.08 | .42 | .13 |
| Permanent, imagined .25 | 75.00 | 6.75 | −3.35 | 39.97 |
| .25, correct | 75.00 | 6.75 | 1.38 | 2.41 |
| Independent uniform shuffle | 75.00 | 6.75 | 2.90 | .52 |
| Deterministic rotation | 75.00 | 6.75 | 3.29 | 0 |
| Bayesian reset learning | 60.55 | 5.45 | .97 | 4.17 |
| Mixed types | 59.01 | 5.31 | .87 | 4.49 |

The 48 uncongested economies never need protection. In the 144 congested
economies an active reserve always saves exactly one order. Total gain is
108−36=72 per funded epoch, mechanically. This identity is checked in every
run. No financing failure here. The incidence difference between imagined
and realized mobility is therefore especially informative. Stable approval
alone cannot establish that the risks being insured are real.

## Decision and transition checks

Each new origin uses Cycle 5 pair removal contacts at turn 160. The lower
knowledge contact at turn 250 defines a fallback **position**. Knowledge
is then held outside the simulation. One emergency per 100 days, always
the same position loads. Priority and reserve draws attach to positions.
Uniformly permuting people preserves all resources, order opportunities
and the entire demand profile. A .25 reset probability includes the chance
of returning to the same position. Disjoint hash addresses index resets,
permutations, base and reserve assignments and fixed personal types.

For a risk-neutral secure voter the discounted weight on the initial
position must be ≤2/3 when excess demand exists. With five undiscounted
epochs the reset threshold is .2043242554. Formation under common beliefs
therefore jumps from 23 to 144 economies. Once formed, stationary common
beliefs keep the count fixed in these arms. This is a property of the
contract and transition kernel. It is not spontaneous institutional agency.

- Rare .01 and persistent .10 resets produced 11.98% funding. At .50 and
  independent reassignment it was 75%. Actual .25 with perceived .10
  produced 11.98%, perceived .60 produced 75%. Expected mobility alone
  suffices for approval. Unaware buyers observe their current position.
- With actual .25, present-only, current plus one and three-epoch planning
  all produced 11.98%. Full five- and ten-epoch leases produced 75%.
  Keeping the five-epoch lease but discounting by .8 reduced it to 11.98%.
  Reassignment opportunities only every fifth epoch yielded 11.98% for
  both five- and ten-epoch contracts. A one-period lease cannot insure a
  change occurring after it expires. A binding indefinite charter at .95
  or .8 yielded 75%. This solves discounted lifetime choice once and
  provides no evidence about voluntary renewal.
- Deterministic rotation advances each person by one position. Asymmetric
  mobility swaps one uniform exposed and one uniform safe position with
  probability .8 when both groups exist. With k exposed positions the
  respective exit and entry hazards are .8/k and .8/(8−k). Aggregate
  exposure conservation constrains their ratio. Both regimes funded 75%.
  The rare arm uses occasional economy-wide shuffles, with no added losses.
- At .10 mobility, exponential flow utility with coefficient .012 raised
  funding to 75%. Expected utilities compare protected and unprotected
  Bernoulli receipts after dues. These are additive discounted flow
  preferences. No wealth dynamics or utility from provision itself.
- Fixed personal types in mixed use perceived .25 times a uniform factor
  in [.25,1.75), horizons 2 or 5, discounts .7 or .98, and neutral or
  risk-averse utility, independently indexed. Isolated belief, horizon
  and discount differences yielded unbroken shares 59.90%, 49.48% and
  44.79%. Risk heterogeneity alone at .10 yielded 53.13%. Mixed held
  33.33%. The mixed comparison changes mean valuations as well as dispersion.

## Survival, mobility and exact long-run dynamics

Founders are seed histories with protection on the first ballot. Survival
means no missed funded epoch yet, regardless of later reconstruction.
At 10, 50 and 100 epochs 102, 73 and 64 of 111 mixed founders survived.
For learners 114, 72 and 65 of 144 survived. Mixed votes changed for 16.3%
of people per renewal on average. Across upward moves to safety 61.66%
went from yes to no. Across downward moves 61.71% went from no to yes.
These are descriptive transition ratios, not independent samples.
The corresponding homogeneous .25 rates were zero. At .10 both were 100%.

For mixed types compute a binary ballot for every person-position pair.
Count approved assignments using subset dynamic programming, then verify
by independently rebuilding expected utility with a forward recursion
and checking all 192 × 8! = 7,741,440 assignments. Let f be the approved
fraction and s=.75^5 the probability of no reset between renewals.
With any reset, assignments become uniform. Exit probability conditional
on active is (1−s)(1−f), entry conditional on inactive is (1−s)f whenever
the conditioning state exists. Thus stationary funding is f. Conditional
survival for n ballots is [1−(1−s)(1−f)]^(n−1).

- 39 histories approve every assignment, 55 approve none, 98 can switch.
  In those 98 both collapse and reconstruction occur almost surely over
  an infinite sequence under the independent reset model.
- Mean stationary coverage is 58.16%. Expected first 20 ballots give
  58.14% versus 59.01% realized. Only 39/111 mixed founders can survive
  forever, although 64 survived the observed 20 ballots.
- Mixed early versus late funding showed a late increase of 1.82 pp
  [−2.86, 6.51]. In the sixteen million-day extensions mixed funding
  averaged 52.96% with 185.5 lapses per history. Learning reached 74.78%
  coverage, yet only 3/16 remained uninterrupted. Extensions use nested
  prefixes. Between-panel changes also reflect differing seed composition.

## When mobility ends

Learners see reset notices, including redraws leaving their own position
unchanged. With Beta(1,3) initial beliefs the posterior mean is
(1+notices)/(4+opportunities). They assume stationarity. At the midpoint
the actual probability drops to zero before the next change of positions.
Informed voters immediately switch to 11.98% coverage. Frozen expectations
sustain 75%. Learners average 26.20% after the stop, but reach 12.50% by
the last lease. With no further notices the numerator stays constant and
the denominator grows. Crossing below .204324 eventually removes the
additional support. The lag scales with prior experience. There is memory
without permanent hysteresis in the learning rule. Frozen beliefs impose
persistence by assumption. No claim about irreversible institutional power.

## Reproduction

Node 18.20.8, Python 3.12 with SciPy. On Mac use the guarded single-worker
runner with nice 12, 64 MiB old heap and pressure, RSS, disk and timeout
checks. STOP in a job directory interrupts at a guard check. Resume with
identical code and plan. For the original pilot use 59dce24 and pilot.json.
For the audit use the archived [Cycle 6](cycle6_results.md) held directory.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
s=scripts/astra/cycle7
py=.venv/bin/python
d=$(mktemp -d .agentworld/c7.XXXXXX)
node $s/audit.mjs .agentworld/astra/cycle6/held "$d/audit.csv"
node $s/check.mjs
$py $s/run.py "$d/preflight" $s/bench.json
for p in held long million; do
  $py $s/run.py "$d/$p" "$s/$p.json" || break
done
$py $s/report.py "$d" "$d"
node $s/stationary.mjs "$d/held" "$d/stationary.csv"
node --max-old-space-size=64 $s/enumerate.mjs "$d/held" "$d/stationary.csv"
node $s/pack.mjs "$d/held" "$d/Moving-Positions.html"
```

| Modeled days | Emergency draws | Default ballots | Benchmark seconds / peak MiB | Panel seeds | Summed worker seconds / peak MiB |
|---:|---:|---:|---:|---:|---:|
|10,000|100|20|.278 / 54.14|192|30.39 / 58.23|
|100,000|1,000|200|.247 / 61.98|32|6.37 / 64.06|
|1,000,000|10,000|2,000|.539 / 69.81|16|8.21 / 73.31|

Single benchmark timings include launch overhead. The largest duration
uses seven arms. Worker sums exclude pauses. Ordinary days have no
incremental state. There are only 192 independent histories in total.
In the CSVs firstFail is the first unfunded epoch index, censored at
duration, zero for non-founders. Active, early, late, pre and post are
fractions over the stated periods. See survival.csv for conditional curves.
The portable viewer replays a contested example, seed 112002, regenerated
and verified against its saved aggregate. Live ballots use the same starting
network with a randomly assigned seat and a concealed reset rate drawn
from 0, .10, .25, .50 and 1. Viewer-only decisions and majority mode
are hypothetical. [Interdependence](cycle7_interdependence.md) remains
a separate specification.
