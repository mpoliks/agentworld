# C5C · Shared versus independent responses to a queue

**Scripted simulations — no LLM decisions.** Exploratory reuse of the
320 original C5C histories, seeds 101001–101320. No fresh confirmation.
This analysis follows the [two benchmark checks](r2_delivery_checks.md).
It does not explain the board result by assumption.

## Design recorded before the full replay

Keep the five snapshots, priority permutation, menus, daily service calendar
and deadline of the delivery checks. At each snapshot compute each buyer's
first choice and the route the counts script would select. Only buyers
with an actual change participate in a switch lottery. Their old supplier
is oversubscribed and their new one has apparent spare capacity. This is
a plausible response to preliminary counts. It is not a best response
proof. All arms have the same counts and no advance access to shocks.

Compare a single shared Bernoulli draw against independent draws with
identical marginal probability p per mover. Enumerate all subsets of the
at most eight movers, including nobody and everyone. Thus the two arms
have the same expected switch count and identical individual route
probabilities. The intervention changes correlation alone. Also show
never and always switch and the previous board convention as separate
descriptive comparators. A board can ration access and change marginals.

Primary exploratory contrast is shared minus independent timely delivery
per opportunity at p=.5, rotating menus, two slots and .65 daily service.
Report paired seed means, descriptive 95% t intervals, seed signs, and
person-level expected delivery differences averaged over five probes.
Show reservations, reconstruction costs and the chance all eight deliver.
Report .10 service, three slots, fixed menus and p=.25 and .75. Use zero
and one as identity checks. One seed supplies one paired difference.
Include all histories. Never select only those with room to switch.
No multiplicity-adjusted inference or claims about model behaviour.

## What is already implied

For supplier j, let n be initial demand, b the number of prospective movers
and c capacity. All movers at j move in the same direction because sources
are overloaded and destinations have spare capacity. With x movers,
reservations are f(x) = min(c, n ± x). Concavity puts f above the chord
joining x=0 to x=b. Taking expectations at E[x]=pb shows independent
switches must weakly outperform the shared draw in expected reservations.
Equality holds with no interior capacity crossing or degenerate p. This
is a mathematical constraint, not evidence against communication.
No such argument establishes timely delivery under heterogeneous readiness
and priority, individual gains, or the probability of complete service.
Check these separately. Test a constructed sign reversal and no-choice cases.

## Exploratory results

Design commit `af8090d`. The two lotteries differ in whether prospective
movers flip a single coin together or a separate coin each. They do not
change any buyer's chance of choosing either route. Exact enumeration
averages over those coins conditional on the observed histories, hidden
priority and simulated service calendars. It does not integrate over all
possible calendars. The original C5C outcomes remain unchanged.

| Rotating, two slots, p=.5, service .65 | Shared | Independent | Shared minus independent (descriptive 95% interval) |
|---|---:|---:|---:|
| Reserved | 85.73% | 88.61% | −2.88 pp [−3.12, −2.64] |
| Delivered by day 12 | 84.88% | 87.73% | −2.85 pp [−3.08, −2.61] |
| All eight delivered at a snapshot | 37.94% | 48.44% | −10.50 pp [−11.56, −9.45] |
| Reconstruction spending per opportunity | 3.165 | 3.275 | −0.109 [−0.120, −0.099] |

Shared switching left more slots unused. It also spent less because only
accepted routes pay for reconstruction. The experiment does not price
communication or assign a value to delivery, so it cannot rank net welfare.
Only 782 of 1,600 rotating snapshots at capacity two had at least two
prospective movers. All snapshots enter the estimate.

Of 320 histories, 280 had lower expected timely coverage under the shared
draw, 40 tied and none improved. Of 2,560 buyer histories averaged over
five snapshots, 851 lost, 1,698 tied and 11 gained. The range was −32.5 to
+5 percentage points. These are differences in delivery probabilities,
not earnings or independent samples. Five probes cannot establish persistence.

| Shared minus independent delivery, p=.5 | Service .65 | Service .10 |
|---|---:|---:|
| Fixed, either capacity | 0 pp | 0 pp |
| Rotating, two slots | −2.85 pp | −1.75 pp |
| Rotating, three slots | −0.99 pp | −0.63 pp |

At two slots and .65 service, changing p to .25 or .75 gave −2.17
and −2.06 pp. Fixed menus had no joint switching opportunities.
Under the primary conditions the previous first-choice, always-switch and
board scripts delivered 81.56%, 88.20% and 88.80%. Always switching can
outperform both lotteries. The experiment isolates correlation at fixed
marginals. It gives no general reason to discourage shared information,
collective action or a higher propensity to change suppliers.

## Why the delivery result can reverse

In the constructed test, A has two slots and four claimants in priority
order. The first two can switch to an empty B with two slots. Only the
third claimant cannot rebuild in time for the sole available service day.
When both or neither switch, that buyer is either one of two remaining
claimants or excluded. When exactly one moves, the third takes a slot
from the fourth. Expected deliveries across A and B are 2.5 with a shared
fair coin versus 2.25 with independent coins. Expected reservations tie.
This constructed example is excluded from all estimates.

## Reproduction

From the repository root, omit the archive argument to regenerate inputs
from the original screen. The second command below uses local archived
probes. No raw records need to be written.

```bash
set -eo pipefail
node scripts/astra/replication/synchrony.mjs --test
node scripts/astra/replication/synchrony.mjs .agentworld/astra/cycle5c/fresh |
  .venv/bin/python scripts/astra/replication/synchrony.py |
  diff - outputs/astra/replication/synchrony.csv
```

[All 24 cells](../../outputs/astra/replication/synchrony.csv) use fractions
for R, D and full. The last is the probability all eight deliver at one
snapshot. Estimates average the five probes per seed. Intervals use 319
degrees of freedom. Signs refer to D. Independent acceptance probabilities
are cross-checked by recursively counting higher-priority claims at each
supplier, then applying route readiness. All 1,280 first-choice reservation
rates matched archived C5C results. Regenerating indices 0, 45, 90, 135,
180, 225, 270 and 319 reproduced their fixed and rotating probes exactly.

A separate test would be needed to see whether communication actually
correlates choices. Repeat responses on identical menus, compare within
buyer route frequencies and between buyer correlations, and shuffle whole
response replicates independently across buyers within case. Keep each
buyer's route frequencies exactly fixed. Do not infer this behavioural
mechanism from the imposed coin or the scripted board convention.
