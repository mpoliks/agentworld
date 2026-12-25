# H6 · Production and access to deep sites

Scripted simulations — no LLM decisions. Prospective follow-up to [machine grants](../research/h6_machines/README.md), anchored to Sandbox d1455f6 and analysis e4179ca. The earlier marker result motivated the design. No model calls, operator histories or changes to the engine. Fix before examining new outcomes.

## Matched interventions

Keep the original builder, map generator, initial bodies, independent assignment permutation, payout and maintenance. Each of 24 people can still gather by hand. Twelve receive machines at eleven deep sites and one surface site. Run both complementary assignments on each map, using the same initial world, without conditioning on actual transfers. Development seeds 916000–916001. Hold out 916100–916123. Each map supplies one independent observation. Horizon 120 days. One additional no-grant baseline per map.

Cross two switches in the grant arms.

* Production off or on. Remove only gathering actions of initially granted diggers in the off arm. Both arms have the same headcount, body, site, owner, initial energy, nightly run cost, upkeep policy and three-machine cap. Self-built diggers always operate. Idle machines can consume replenishment. The production contrast includes avoided idle burden, wear, payouts and depletion.
* Open or blocked for construction. Blocked is the existing builder, which skips any occupied deep site. Open ignores only initial grants in the builder's vacancy test. One endogenous installation may therefore accompany a grant, subject to the same remaining reserve threshold, travel and material costs. All builders, including recipients, have the same opportunity. The resource is still finite. This is a scripted location decision, with no malicious exclusion and no new legal title.

## Tests

Primary outcomes are mean mornings lived per person capped at 120 in recipients R and peers U, their gap G=R−U and population mean W=(R+U)/2. Average duplicate identities across the complementary assignments by role before comparisons. Code IO, IB, PO, PB for idle/open, idle/blocked, productive/open and productive/blocked. Decompose PB−IO into production with open sites PO−IO, blocking with idle machines IB−IO, and interaction (PB−PO)−(IB−IO). Also report blocking with production PB−PO and production under blocking PB−IB. Compare every arm against no grant, and include the IO minus baseline residual in the accounting. A gap can arise through peer losses without any absolute gain to recipients.

Call a channel material for the gap if its paired estimate is at least 3 days in magnitude and the approximate 95% map-level interval excludes zero. Use the same descriptive benchmark for recipient and peer days. Compare absolute sizes of the three decomposition terms, report signs and allow offsetting effects. Do not rank mechanisms from the gap alone. Estimates are conditional on this policy. No familywise testing or claim of universal thresholds.

Secondary outcomes: survival after the final night, grant payments, fraction getting any grant payment, new machines per person and fraction of builders placing one, gross energy gathered from deep reserves by grants and new machines, total energy collected, energy spent. Record individual histories locally as outcome rows, retain aggregate map contrasts. Report matched differences, standard errors, intervals and map signs. Shared initial maps and assignments do not guarantee identical later random streams. Check original solo and baseline results on development maps before the held-out run. Use at most two CPU workers and per-map checkpoints. Distinguish any subsequent diagnostics.
