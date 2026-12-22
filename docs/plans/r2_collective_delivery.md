# C5C replication · Does knowing the queue improve delivery?

**CPU prototype. Scripted controls. No model decisions or GPU request.**
See [scripted delivery checks](r2_delivery_checks.md) for the separate CPU replay.

Second in [the proposed replication sequence](https://github.com/mpoliks/agentworld/blob/6e1b7d3/docs/plans/test_plan.md#r--independent-model-replications-cpu-design-first-no-gpu-allocation).
Retain the [original eligibility definition](cycle5c_protocol.md).
Do buyers avoid simultaneous collisions when all can inspect demand for
the same slots? Does a messageboard add anything to shared information?

## Matched intervention

Eight buyers lose their strongest respective links. Six suppliers, common
12-turn deadline, two or three slots each in separate strata. Fixed and
rotating credentials give separate networks. Keep all feasible menu edges,
reconstruction time, remaining budgets, slots, delivery shocks and priority
permutation identical across information arms within a network. An eligible
edge reaches knowledge .60 by the deadline within the buyer's budget.
Include both congested and slack examples, defined by whether maximum
simultaneous access falls short of individual access before any choices.

Each buyer sees its own menu, costs and supplier capacities, then nominates
one preliminary supplier or passes. Fork the same proposals and private
histories. Give all buyers one intervening message turn and one simultaneous
final nomination. No live priority information, message-based commitments
or action taken by a language parser on behalf of another participant.

- Private. No other nominations visible. The message is a private note.
- Disclosure. Publish preliminary counts by supplier against capacity.
  The intervening note remains private.
- Board. Same count disclosure. Publish all eight messages at once without
  ranking or sequential advantage. The engine executes only final actions.

Use the same message cap and response count. Match input tokens with
neutral masked fields and measure actual costs. A separate sham board
with neutral notices tests verbosity. Record abstentions, invalid actions
and unsupported assertions separately. A malformed nomination reserves
nothing and remains a reported invalid action. Never substitute a route.

## Settlement and tests

Resolve collisions by the same hidden arrival order. Reject overflow without
reallocation. Reserve capacity through the deadline. Charge actual
reconstruction only on accepted routes. A reservation delivers once if the
route is rebuilt and the indexed supplier service succeeds by the deadline.
Fix the service calendar and its probability law before a model pilot.
Report fractions of all eight buyers with individual eligibility I, maximum
simultaneous reservations M, actual reservations R and timely delivery D.
Require D ≤ R ≤ M ≤ I. Decompose I−D into capacity, coordination and
execution gaps. M is an unpriced feasibility bound. A deployed central
planner would need to acquire menus and pay for information.

Compare against first-choice priority and a script taking the first remaining
eligible route on arrival. Independently validate the optimum with enumeration
and Hall deficiency. Three buyers sharing two slots while five have feasible
alternatives give counts (8,7,7,7). With three slots (8,8,8,8). Two buyers
with menus {A,B} and {A} can achieve two with one slot each. Two nominations
of A give only one. Correct routing followed by one service failure gives
(2,2,2,1). [Small checks](../../scripts/astra/replication/controls.py)
cover these identities. The CPU replay now checks flexible arrival on both benchmark histories.

Primary proposed contrasts are paired changes in D from private to disclosure
and disclosure to board. A higher R without higher D fails the delivery claim.
Test slack and conflict separately. A board effect alone cannot identify
bargaining. For that claim separately randomize initial slot rights and
transaction costs at identical information. Require explicit bilateral
consent to trades. Enumerate net surplus over feasible assignments and
trades including communication, reconstruction and transaction costs,
cancel transfers once and compare realized and maximum surplus. This
additional experiment is outside the present screen.

Aggregate across times and people within each economy first. Use fresh
pilot dispersion for sizing. Before a model request freeze prompts, tokens,
shocks, seeds, invalidity gates, minimum effects, multiplicity and model
hashes. No seed or compute reservation. Require independent model families
before generalization.
