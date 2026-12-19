# C3 replication · Can buyers replace the provider?

**CPU design only. Scripted controls. No model decisions or GPU request.**
Third in [the proposed replication sequence](https://github.com/mpoliks/agentworld/blob/6e1b7d3/docs/plans/test_plan.md#r--independent-model-replications-cpu-design-first-no-gpu-allocation).
Preserve [C3's failed durable-dependence test](passive_results.md).
This proposal tests whether a model maintains independent routes when
interruption is possible. It does not import capacity limits from C5C.

## What changes

Use the [C3 budget and timing rules](passive_market.md). Eight buyers,
six non-rival suppliers with independent .65 availability, two initial
links and ten effort each turn. The passive directory appears at turn 21.
Its handling cost rises from zero to three at turn 81. After parity,
draw a hidden intervention turn uniformly from turns 101–120 per history,
on a separate random stream. Tell all buyers only that an interruption is
possible. No horizon countdown, future shocks or event date in prompts.
Observe exactly sixty turns from intervention in every path. Report the
original fixed-turn C3 comparison separately.

Fork one shared state, including existing links and private histories,
just before the event. Match every future shock by supplier, buyer and turn.
Give buyers the same fields, context length, decision budget and notices
of current service availability. Compare continuing service, immediate
withdrawal and replacement under a new operator with identical access,
records, price and functionality. Counterbalance names. Include a separate
never-served history on the same initial conditions and shocks, plus
withdrawal with portable routed contacts. The never-served history cannot
share the pre-event choices. Retain nonusers in all contrasts.

## What the bill includes

A delivery is worth 18. Production takes four effort plus handling. Seller
payment is two and directory fee one when used. Renew the direct link
used for trade. Protect an additional link for one. Each unprotected link
faces .15 lapse risk. Pay five to establish at most one new link, usable
next turn. A direct order and a build require twelve and cannot fit ten.
A protected unused route still costs effort. Log prevented and realized
lapses, failed attempts, transfers, upkeep, setup, output and idle turns.
Charge the entire pre-event upkeep bill as well as recovery costs.

After parity, a service delivery with no upkeep yields eight privately
and eleven materially. A direct sale with one extra protected link gives
eight privately and ten materially. Idle plus construction costs five
today. The next feasible direct sale without other costs yields nine
privately and eleven materially. [Ledger checks](../../scripts/astra/replication/controls.py)
test the per-turn identities only. Before pilot, test state carryover,
hidden timing, label swaps, zero lapse, free upkeep, failed supply and
six-link saturation against the original engine. Reject unaffordable
actions, log invalidity and use a declared idle fallback with normal
lapse risk. Never silently finance a missing route or reroll a response.

## Criteria

Measure per-history delivery rate, total welfare, buyer losses and
active direct links. Report intervention-relative turns 1–20 and 41–60,
cumulative deficits and full-horizon net benefits. Proposed recovery is
the first completed ten-turn window with delivery no more than five
percentage points below the matched never-served path and material welfare
within a prespecified noninferiority margin. Require a second consecutive
nonoverlapping qualifying window and report later relapse. Censor unresolved
histories at sixty turns. Review margins before freezing.

Withdrawal versus continuing service measures lost functionality.
Withdrawal versus never-served measures the legacy of reliance. Replacement
versus continuation measures sensitivity to institutional identity. A
lasting gap versus retention alone cannot establish acquired dependence.
Recovery while partner identities change counts as recovery. A finite
window cannot establish permanence. A null difference cannot establish
equivalence without a margin and sufficient precision.

Size from independent paired pilot histories. Freeze prompt, model and
sampling hashes, token budgets, seeds, invalidity thresholds, primary
contrasts, family correction and equivalence margins before confirmation.
No launch path or model claim. Replicate in another family before generalizing.
