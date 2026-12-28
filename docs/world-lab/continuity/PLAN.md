# C1 · Can voluntary support coexist with private reserves?

Prospective exploratory CPU screen. Scripted policies only. The actors are symmetric. We test support as a possible equilibrium and compare a reciprocal convention with independent self-insurance. We cannot infer that agents invent the convention.

## Physics and choices

Two neighbors each begin with an empty store. Each turn each independently harvests zero or two units with equal probability. For correlated weather, with probability ρ both use a shared harvest instead. The draws are indexed independently of actions. Each can use one unit per turn for one point of immediate material benefit. Unused units store up to capacity B per person. Overflow is lost. No borrowing, negative inventories or terminal liquidation. Objective is own discounted service over an indefinite future. Taking one when able is optimal under independent saving because delaying can add at most one future service per unit.

Both observe the local stocks and harvests. When one lacks a unit and the other has enough to use one and send one plus a transport loss f, the latter chooses whether to send. Transfers beyond immediate need and deliberate sabotage are outside the action space. Acceptance is free. Policies:

* Save independently.
* Send only if the transfer uses surplus that would overflow. This incurs no forgone saving.
* Send whenever physically eligible. Refusal permanently switches the pair to independent saving. This is a stipulated social response, with no external enforcement. Evaluate the rule even if it is unstable.

For each eligible local state, compare own service plus discounted expected continuation after sending against keeping the unit then saving independently. Both actors must weakly prefer continuing in every eligible state. Also check each actor's option to leave for independent saving in all other states. Solve values exactly by a finite transition matrix and use numerical tolerance 1e-10. Never use future draws in a decision. A policy that fails this test is a counterfactual, not voluntary equilibrium evidence. Search no other equilibria. Full support can fail while partial support works.

## Frozen grid and readouts

B in {0, 1, 3}, f in {0, 1}, ρ in {0, 0.75, 1}. Discount factors 0.5, 0.95 and 0.99. Flag no-op support separately. Primary outcome is the minimum deviation margin and paired mean service difference from saving at turn 4096 for B=1, f=0, ρ=0, discount 0.95. Include overflow-only and other grid cells as sensitivity analyses.

Run 256 independent pair histories, seeds 53000 through 53255, matched across arms, checkpoints at 64, 512 and 4096 turns. Generate four fixed independent streams per seed for the two private harvests, common switch and common harvest. Report cumulative per-person service difference, approximate 95% normal intervals over paired history means, transfer rate per pair-turn, fraction of pairs with any member losing and fraction with the same person cumulatively behind at all three checkpoints. Negative controls are perfectly common shocks and B=0 with free transport. Check flow conservation, symmetry, accounting for spoilage and transport, and matrix residuals. Retain all cells and failures. No raw trajectory publication.
