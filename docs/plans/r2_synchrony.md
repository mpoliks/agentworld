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
