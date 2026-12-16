# Passive matching · N1–N3 market specification

Isolated CPU extension of the [necessity design](https://github.com/mpoliks/agentworld/blob/ws/N1-necessity/docs/plans/cycle2_necessity.md), with
one important simplification. Agents are buyers organizing production. Six
suppliers are non-rival sources, each independently available with probability
.65 per turn, common to eight buyers. There is one unit of potential final
demand per buyer per turn. Suppliers have no policy. Network effects here
come from access to the same supply shocks. There is no queue or competition
for labor. Nothing requires output to pass through an intermediary.

## Decisions and accounting

Each buyer starts with two random direct links. Each turn, production uses
4 effort units plus 3 for direct handling. Passive matching can reach any
available supplier. Its handling cost starts at zero and rises to 3 when
the original advantage ends. The directory charges a fixed fee of 1, has
no balance-dependent actions and cannot block exit. A buyer can contact
any missing supplier independently for 5 effort, up to one new link per
turn, usable next turn. Reaching a supplier through the service does not
automatically establish a direct relationship. That distinction between
a transaction and a reusable credential is a strong modeling assumption.

Each turn's budget is 10 effort units. Idle is feasible. A direct transaction
renews the chosen link through use. The buyer can independently protect
other links at 1 effort each (N3 sets this cost to zero). Any unprotected
link faces a .15 lapse hazard, regardless of trade route, even when idle.
No relationship is deleted by brokerage itself. N2 transfers all previously
routed supplier records into immediately usable direct links once, free at
withdrawal. This optimistic intervention tests information recovery jointly
with reactivation. It cannot separate the effects of the two.

A unit delivered yields final value 18. Buyer return is value less effort,
seller transfer 2 and service fee when used. Total welfare adds back both
transfers, so only output and actual effort count. Nominal activity is seller
receipts plus fees. Money is a flow ledger with unconstrained settlement.
There is no credit rationing or direct bonus for using a broker. Setup,
maintenance and production draw on the same limited resource.

## Information and policies

Buyers know current availability of their links, whether a service match is
available and today’s terms. No policy receives turn, experiment identity,
future shock or scheduled changes. Conditional on current terms persisting,
all links are exchangeable. With k links, i protected including any direct
use, and b new links, next count is i + b + Binomial(k−i,1−lapse).
The next supply state has probabilities (1−p)^6 for no supplier,
(1−p)^k − (1−p)^6 for only outside supply and 1 − (1−p)^k for direct supply.
Off-service states collapse outside matches to unavailable.

- Rational buyers maximize stationary expected discounted private returns at
  .93 via value iteration (residual below 1e-10). This is optimal under
  current-regime beliefs, not foresight about regime changes.
- Bounded buyers use two Bellman iterations starting at zero.
- The rule favors immediate delivery, cheapest current handling plus fee,
  direct on ties, one protected link when possible and rebuilding from zero.
  It does not generally preserve every free link.

Optimizers compare values rounded to nine decimal places, favor protection,
then direct trade, then fewer builds. Unrounded values drive iteration.
Exogenous availability, buyer priorities, link hazards and unrelated outages
use separate BLAKE2b keys (seed, time, event, buyer, supplier). Decisions
never advance another path's shocks.

## Arms

All paths share turns 1–20 without a service. The principal path introduces it
at 21, ends its handling saving at 81 and removes it at 101 through turn 160.
Never, continuous saving, retain at parity, remove, port, replace, unrelated
shock, parity from entry, parity from entry then remove, and a cost ramp
form ten trajectories. Replacement changes operator identity alone with
perfect continuity. The outage stops production at turn 101 for a random
subset equal in count to turn 100 service users. They can still maintain
or build using the no-service decision rule. This matches affected headcount,
not duration or realized severity. The ramp uses handling 3, 1, 0, 1, 3 in
successive 20-turn blocks beginning at 21, staying at 3 thereafter. Compare
same-price use on the return path with the always-parity control to separate
history from elapsed time. The directory's wider reach persists at parity.

The pilot varies one parameter at a time. Stable contacts have zero lapse,
scarce and abundant supply use .35 and .95, cheap and costly setup use 2 and
8, high fees use 6, fast lapse uses .45 and slack budgets use 14.
All configurations run with maintenance cost 1 and 0, every policy and arm.
