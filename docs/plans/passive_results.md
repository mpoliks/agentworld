# Can passive brokerage create a need for itself?

**An avoidable short-run vulnerability arose. Durable dependence failed the
specified test.** Rational buyers allowed direct contacts to lapse because
renewing them was costly and the directory could reach every available seller.
The directory never made choices. Removal was disruptive, yet buyers rebuilt
and ended ahead over the full horizon.

[Market](passive_market.md) · [Frozen tests](passive_protocol.md) ·
[Seed rows](../../outputs/astra/cycle3/holdout.csv) · [Estimates](../../outputs/astra/cycle3/estimates.json)

## Scope and reproducibility

Model 238d75a, pilot e76d03b, protocol and analysis bd3a49a. No changes to
the canonical engines. CPU-only internal replication with 32 fresh seeds,
76001–76032. The design was published on a workstream branch before the
runs, without a shared main merge. All 7,680 held-out trajectories completed
(32 × 4 settings × 3 policies × 2 maintenance costs × 10 arms). A separate
16-seed exploratory panel ran 8,640 paths over nine settings. These are
matched alternatives sharing shocks, not independent samples of that size.

Unless noted, results are mean paired contrasts for the base rational buyer
with paid maintenance. Intervals are seed bootstrap 95% percentiles. Positive
deficits mean the removed path performs worse. Welfare is delivered value
less effort per potential order, with fees and payments treated as transfers.
All 32 seeds are retained.

## What changes at withdrawal?

The original economy filled 89.7% of orders in turns 1–20. With lower
handling cost 99.8% of all opportunities used the directory. Even at handling
parity 99.0% still used it in turns 81–100. The directory retained its
broader supplier access. Buyers had 2.215 [2.145, 2.293] fewer active links
at turn 100 than the never-served control. Direct readiness fell by 88.5
percentage points relative to that control. Previously routed records absent
from active buyer links represented 99.7% of potential pairs during this
phase. This is a measure of active access, not literal exclusive knowledge.

| Contrast | Estimate | 95% interval |
|---|---:|---:|
| Retain minus remove, welfare 101–120 | 3.536 | 3.373 to 3.696 |
| Never minus remove, welfare 101–120 | 1.291 | 1.149 to 1.438 |
| Never minus remove, delivery rate 101–120 | 8.22 pp | 7.19 to 9.28 |
| Additional removal loss attributable to the initial handling saving | 0.003 | −0.012 to 0.024 |
| Port minus remove, welfare 101–120 | 1.966 | 1.823 to 2.109 |
| Paid minus free maintenance, early deficit | 1.240 | 1.096 to 1.387 |
| Never minus remove, welfare 141–160 | −0.018 | −0.133 to 0.092 |
| Never minus remove, links 141–160 | −0.008 | −0.033 to 0.019 |

All three vulnerability criteria passed. The larger retain contrast includes
the continuing usefulness of search. Only the never contrast measures loss
relative to independent development. The early discount was unnecessary
for a similar withdrawal loss in this model. Its incremental effect remains
unresolved. Do not equate handling parity with removal of all productive
advantages.

## Transition, hysteresis and lifetime accounting

The unrelated outage was similar on day one (15.824 welfare loss versus
15.750 for removal, both against retention). Its 20-turn average loss was
0.791, compared with 3.536 for removal. A one-turn outage cannot control for
the permanent loss of a route. The removed path spent 8.65 more effort per
buyer establishing links in turns 101–120 than never served. Median recovery
confirmation was 24 turns after removal, 20 with transfer, and 21 after
the unrelated outage against retention. The earliest possible confirmation
is 20 turns. No base rational paid path was censored.

At equal handling prices the raw ramp use gap was 61.9 percentage points.
Against contemporaneous parity from entry it was only 2.30 [0.47, 4.69]
points, positive on six seeds. Time exposed to the directory explains much
of the apparent loop. This is weak evidence for a distinct price-history
effect. The late deficit minus the specified 5% margin was −0.456
[−0.567, −0.348]. That rejects durable material dependence over this horizon,
even though retained users still do better. No claim about infinite time follows.

Relative to never served, through turn 100 the gain was 365.69 welfare units
per buyer. After removal the gross positive deficit summed to 53.43 and the
net deficit to 25.09. Lifetime net gain was 340.60 [333.73, 347.88], with
6.82 extra deliveries and 93.33 extra nominal receipts per buyer. Thus temporary
fragility and lifetime benefit coexist here. All held-out seed-level removal
paths beat their never-served match on cumulative welfare, even outside the
primary setting. The 60-turn subsidy in handling effort, non-rival supply
and short rebuilding time matter for this result.

## Attempts to falsify the mechanism

| Setting | Broker use at parity | Link gap at 100 | Early welfare deficit | Late deficit |
|---|---:|---:|---:|---:|
| Rational, base | 99.0% | 2.215 | 1.291 | −.018 |
| Rational, free maintenance | 5.5% | .090 | .051 | .006 |
| Rational, no lapse | 5.5% | .090 | .051 | .006 |
| Rational, cheap setup | 41.1% | 1.918 | .320 | .005 |
| Rational, high fee | 35.1% | 1.199 | .630 | .041 |
| Two-period planner, base | 99.8% | .949 | .880 | .161 |
| Simple rule, base | 36.3% | 0 | .016 | −.007 |

Free maintenance and stable relationships nearly eliminated the disruption.
The simple rule retained one contact and showed no link gap. With free
maintenance the bounded planner had zero early deficit. Portability can
overcompensate because it activates all past records for free. None of these
outcomes imply that brokerage intrinsically destroys capabilities. The
model stipulates access asymmetry, lapse risk and the cost of investment.
It does not stipulate which opportunities buyers take.

Replacing the operator while preserving the complete service reproduced
every buyer action exactly. Identity is irrelevant **by construction**.
Independent competing directories and replacement without inherited
information are required before attributing necessity to the function itself.
The next discriminating control is a portable open directory with no operator.
