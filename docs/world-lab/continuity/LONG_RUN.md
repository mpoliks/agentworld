# C2 · Scripted simulations — no LLM decisions

[Prospective plan](C2.md) · [Results](reentry.txt) · [Program](reentry.py) · [Post hoc timing](crossing.py)

## How long does refusing help have to matter?

A pair can store one unit each. On independent harvests with free delivery, covering every feasible shortage raises the long-run share of needs met by 9.375 percentage points over saving privately. Yet if either party can refuse once and immediately resume the arrangement, keeping the reserve can pay. A six-round suspension is the first tested duration that removes all profitable unilateral exits at discounts 0.95 and 0.99. Sending otherwise wasted surplus requires no suspension. Indifference counts as weak compliance.

With harvest correlation 0.75 the full convention still gains 1.758 points. At discount 0.95 even permanent exclusion fails to sustain it. At 0.99 a 32-round suspension suffices. These horizons belong to this model. Suspension is imposed, never observed to emerge. We do not test joint renegotiation. Ease of reentry is distinct from the physical cost of sending goods.

## A history read too early can give the opposite answer

Expected cumulative difference in percentage points of individual needs met, full sharing minus independent saving. All start empty. Benefits assume the rule is followed even when individually unstable.

| Conditions | 64 | 512 | 4,096 | 100,000 | Last 4,096 |
|---|---:|---:|---:|---:|---:|
| One reserve, free delivery | +9.521 | +9.393 | +9.377 | +9.375 | +9.375 |
| Same, correlated harvests | +1.804 | +1.764 | +1.759 | +1.758 | +1.758 |
| Three reserves, one lost in delivery | +0.084 | −0.088 | −0.110 | −0.113 | −0.113 |

In the last row, the initial gain reverses on turn 112. An exploratory follow-up varied both starting stores together from zero to three. Reversals occur at 112, 149, 169 and 171. At turn 128 even the direction depends on initial wealth. This isolates an inventory transient. There is no institutional inheritance in these comparisons. Future takeover experiments should match physical stocks separately from inherited conventions.

## Computation

At a refusal, use the independent-saving transition for that event. For K future rounds apply the saving Bellman operator K times to the continuation value of cooperation. Compare the resulting payoff with compliance for each party in every observed state. Check against permanent exit separately. The minimum must pass both comparisons. With transition P and mean individual reward r, expected cumulative rewards follow v(t+1) = r + P v(t), v(0) = 0. Matrix powers evaluate long horizons. These are finite-state expectations to numerical precision and add no independent seeds to C1. The physical model has bounded memory. This says little about invention or cumulative changes in authority.

Use NumPy 2.4.4. Run `python3 reentry.py` and compare against reentry.txt, then `python3 crossing.py`. The latter follows the observed reversal and is exploratory.
