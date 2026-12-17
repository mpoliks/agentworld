# Cycle 5 · Specialization with a close substitute

[Design](cycle5_design.md) 46638a7 · [code](../../scripts/astra/cycle5)
· [summaries](../../outputs/astra/cycle5). CPU pilot, 17 December 2026.
Eight matched histories, seeds 98001–8. Internal exploratory evidence only.
No large experiment, new economic endowments, inference or strategic broker.

## Verify the earlier null

For each of 15 possible unordered supplier pairs let c count its buyers.
Enumerate the 319,770 nonnegative vectors summing to eight and weight each
by 8! / product(c!). This covers all 2,562,890,625 labeled assignments.
For each vector sum the integer weights 13^k 7^(6−k) for each of the
64 available subsets of size k by number of buyers served. Divide by 20^6.
There are 704 distinct output laws and 39 distinct probabilities of fewer
than four served. Recover each published never-served law using that
denominator. All 128 matched the exact support.

For each baseline risk b, average r−b, |r−b| and the indicator |r−b|>.01
over the weighted risk histogram. Average the first two across origins and
sum the third. For all laws changing multiply the 128 independent redraw
probabilities 1−mass(baseline law)/15^8. [Reproduction](../../outputs/astra/cycle5/reconstruction.json)
uses integer weighting and final floating-point division.

| Conditional reconstruction statistic | Independent calculation | Observed |
|---|---:|---:|
| Mean signed risk change, percentage points | +0.185984 | +0.229 |
| Mean absolute change, points | 1.068847 | 1.028 |
| Economies exceeding one point | 48.751846 | 53 |
| Probability all laws change | 58.4950% | All changed |

All four supplied predictions reproduce. Ordinary reconstruction remains
sufficient to explain the earlier results. No special concentration effect
is established by the fact that every network changed its output law.

## What changes as people trade?

D is mean absolute effort difference over all supplier pairs for the same
buyer, evaluated at equal access. G is extra production effort when the
best available technology must be replaced with the second best, granting
access to all six. They are hypothetical cost comparisons. Neither includes
onboarding nor the probability the substitute is live. Both begin at zero.
All primary suppliers are identical initially. Every buyer has two randomly
assigned credentials under the same law. Access differences predate learning.

| Mechanism after removal | D turn 20 | D turn 100 | D turns 901–1000 | G turns 901–1000 | Late D never served |
|---|---:|---:|---:|---:|---:|
| Symmetric null |0|0|0|0|0|
| Portable learning |.282|.376|.053|<.001|.045|
| Inactivity only |.029|.097|.085|.026|.090|
| Buyer–supplier knowledge |.173|.393|.494|<.001|.533|
| Portable learning plus inactivity |.278|.380|.256|.020|.202|
| Pair knowledge plus forgetting |.170|.352|.452|.233|.453|

No automatic loss of transaction feasibility is possible. D can be
substantial alongside negligible G. For a never-served buyer that masters
two suppliers and has no experience with the other four, eight of the 15
comparisons differ by one. D approaches 8/15 and G approaches zero.
That specialization can occur entirely without brokerage.

**Portable experience.** After q orders, S = 1−.98^q. Any supplier used
indefinitely reaches the common ceiling. After withdrawal mean skill
reaches .974 by turn 1000. Periodic reassignment reduces late D to .00004.
The remaining spread under fixed contacts can reflect suppliers left
outside the network. A different ceiling rule (linear capped increments)
gives late D .032. Random priority produces .012.

**Inactivity.** After u unused turns, S = .995^u. Unavailable suppliers
are necessarily unused, so every supplier eventually loses its initial
skill under perpetual independent supply shocks without learning. Late
mean skill is .113. Linear loss reaches zero everywhere by the closing
window. Paid upkeep preserves S = 1 and D = 0. Equality can mean universal
proficiency or universal loss. Neither is evidence of institutional power.

**Relationship knowledge.** Mean K across all six alternatives is .594
after withdrawal versus .333 without brokerage. Prior access leaves some
experience with suppliers outside the final two. Removal minus never D
is −.039 [−.057, −.021]. With an independent redraw late D is .563.
With the identical final network imposed on a never-served history it is
.572. The corresponding removal difference is −.078 [−.092, −.064].
The swap holds final topology constant but changes the route and timing
of acquisition. It cannot isolate every feature of prehistory.
Blind priority reduces removal D to .342. Linear learning gives .486.
Allowing unused pair knowledge to decay yields G=.233 after removal and
.228 without brokerage. The maintained gap depends on forgetting and
choice. Brokerage is unnecessary for that result.

**Reversibility.** Reassigning pairs every 100 turns from 201 reduces
pair-learning D by .382 [.362, .402] relative to removal. Total credential
work rises from 10 to 62.97 per buyer and learning expense from 1.78 to
2.82. Realized lifetime W falls from 9634 to 9530 per buyer. This is a
costly experimental intervention. It does not show that voluntary
diversification is privately optimal. With forgetting, rotation gives
D=.366 and G=.274. Diversifying experience need not improve the closest
substitute when knowledge requires renewal.

## Welfare and institutional interpretation

Paired W per opportunity, removal minus never, 95% pointwise Student
intervals over the eight seeds. No correction for multiple comparisons.

| Mechanism | Turns 101–120 | Turns 901–1000 |
|---|---:|---:|
| Null |−1.116 [−1.314, −.919]|+.032 [−.133, .197] |
| Portable learning |−1.249 [−1.463, −1.035]|+.035 [−.144, .213]|
| Inactivity |−1.256 [−1.457, −1.056]|+.018 [−.151, .188]|
| Pair learning |−1.479 [−1.691, −1.266]|+.034 [−.144, .213]|
| Portable learning plus inactivity |−1.262 [−1.473, −1.051]|+.040 [−.139, .219]|

No primary late W estimate supports a large acquired deficit. The
combined technology gives a late D difference of +.054 [−.038, .146]
versus never and +.00029 [−.00009, .00067] versus the matched final
network. There is substantial uncertainty about differences between
random networks. The previous negative evidence stands.

## Measurement boundaries

The [windows](../../outputs/astra/cycle5/windows.csv) contain direct
readiness, link counts, physical fulfillment, nominal payments, credential
setup, training and upkeep, and W inclusive of all these real costs.
Total columns repeat across windows. Supplier cash in snapshots is
cumulative seller payments less knowledge expenses. It is an accounting
proxy, with no savings constraint, buyer balance sheet or reinvestment.
Mobility is mean absolute change in midrank of this ledger from turn 100.
Zeros before turn 100 are placeholders. Efficiency concentration uses
the sum of squared supplier shares of reciprocal production effort summed
over buyers. It measures potential efficiency, not a physical output cap.
The full skill and pair matrices at selected dates permit other measures.
No wealth mobility, inheritance or transmission effects can yet be estimated.

The primary model grants a deterministic effort saving for knowledge and
routes toward efficient offers using freely observed rankings. Thus the
existence of some dispersion after unequal use is partly mechanical.
Supplier-side instruction is charged but always affordable. Buyer work
savings do not alter the inherited credential budget or create more orders.
The network target and its absorbing states remain N4 assumptions. The
same availability shock can produce both inactivity and lost output.
The pilot identifies conditional behavior of these rules. It does not
demonstrate the destruction of every substitute.

## Measured computing costs and next design

[Benchmarks](../../outputs/astra/cycle5/bench.csv) use two separate timing
seeds 98101–2, paired removal and never, combined portable learning and
depreciation. Worker wall time includes startup. Peak RSS excludes monitor.

| Buyers | Turns | Seconds per pair | Maximum MiB |
|---:|---:|---:|---:|
|8|1,000|.42–.81|59.4|
|8|10,000|.51–1.47|66.8|
|8|100,000|8.70–10.50|68.3|
|32|1,000|.75–2.43|61.3|
|128|1,000|1.18–4.10|62.5|
|512|1,000|3.56–10.48|79.7|

The pilot used 104 jobs of six arms, with an extra reconstruction pass
to obtain each network swap. Worker time summed to 42.17 s. Peak RSS
was 68.22 MiB. System pressure was elevated. Three representative
1,000-turn recordings cover all six arms, stored locally.

Eight buyers remain the cleanest comparison with N4. At 512 the same
six suppliers receive up to 64 times as many orders. Late D in the two
timing runs drops to .005–.006, compared with .251–.346 at eight buyers
and 1,000 turns. This is a throughput confound. Scale by independent
eight-buyer neighborhoods or normalize training by available work before
interpreting any population effect.

For a paired two-sided test at .05 with 80% power, approximate
n = ceiling[(2.802 × paired SD / target)^2]. Targets are .05 effort
for D or G and .4265 W. Blank cells indicate negligible observed variance.
The combined late D comparison against never suggests 39 blocks and
rotation against removal 58. Estimates from eight seeds are unstable.
Propose 96 fresh matched origins, eight buyers, 10k turns and a prespecified
primary comparison. Reserve the 100k horizon for processes with replenishment.
At measured rates 96 combined 10k pairs require about 49–141 worker seconds
plus monitoring and pauses. At 100k allow 14–17 worker minutes for that
one contrast. These projections exclude extra arms, recording and long-run
thermal effects. No large panel is scheduled.

## Reproduce in a fresh directory

Use the project Python environment and Node 18.20.8 on macOS. Run one
command at a time. The 4B runner is copied unchanged. Its guards require
access to macOS pressure readings and low-priority scheduling. Checkpoints
resume only with identical plans and code. Use STOP as described in
[the runner notes](temporal_runner.md).

```sh
s=scripts/astra/cycle5
py=.venv/bin/python
d=$(mktemp -d)
node "$s/enumerate.mjs" > "$d/reconstruction.json"
node "$s/test.mjs"
"$py" "$s/run.py" "$d/bench" "$s/bench.json"
"$py" "$s/run.py" "$d/pilot2" "$s/pilot.json"
"$py" "$s/summary.py" "$d" "$d/tables"
```

The timing panel used 33f9c94. The pilot used d1a8795 after restoring the
recording-path field required by the runner. No economic change. The first
recording matched byte for byte. Original N4 arm parity, skill bounds,
training cost reconciliation, network swaps and all representative
turn accounts were checked. Keep raw histories outside Git.
