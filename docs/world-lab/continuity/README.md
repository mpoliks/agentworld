# C1 · Scripted simulations — no LLM decisions

[Protocol](PLAN.md) frozen at 9c33658. [All 108 aggregate rows](summary.csv) and [implementation](support.py). Exploratory, with 256 independent pair histories reused across conditions.

**A pair can benefit from a rule that one member would break.** Two symmetric neighbors harvest, use and store physical units. Either can voluntarily cover a neighbor's shortfall. In the full convention, refusal ends future assistance in both directions. That consequence is stipulated. We ask whether it suffices to sustain participation.

| Harvest correlation | Sharing rule | Service gain over private saving, percentage points [95% interval] | Minimum incentive margin at 0.95 |
|---:|---|---:|---:|
| 0 | Cover all feasible shortfalls | +9.36 [9.32, 9.39] | +1.401 |
| 0 | Send overflow only | +6.23 [6.20, 6.27] | +1.128 |
| 0.75 | Cover all feasible shortfalls | +1.76 [1.74, 1.78] | −0.112 |
| 0.75 | Send overflow only | +0.39 [0.38, 0.40] | +0.071 |
| 1 | Either | 0 | No opportunities |

One unit of storage each, free transport, 4,096 turns. The primary condition raised service from 74.98% to 84.34%. Four pairs had at least one member cumulatively behind after 64 turns. None did at 512 or 4,096. At discount 0.5 even the primary condition fails the incentive test. At discount 0.99 full support in the 0.75 correlation case passes.

**A reversal.** With storage for three, independent weather and one unit lost per delivery, imposing full sharing reduced service by 0.108 percentage points [−0.135, −0.082]. In 87 of 256 pairs the same person was behind at all three checkpoints. The full rule failed the incentive test at all tested discounts. Intermittent losses between checkpoints are unobserved by this measure.

## Interpretation and checks

For each policy, solve V = r + dPV over private stock pairs before harvest. For both neighbors in every feasible observed state, subtract the value of leaving now and saving independently from the value of staying. The minimum is in discounted service units. A negative margin identifies a profitable exit even under the permanent breakdown assumption. A positive margin is conditional on that assumption. Overflow transfers preserve the donor's stocks exactly and require no material sacrifice. The conventions are given and nobody acquires a transferable claim. This cannot establish spontaneous insurance, lending or governance.

Run `OPENBLAS_NUM_THREADS=1 python3 support.py | diff -u summary.csv -` with NumPy 2.4.4. Two runs matched. Independent 700-step Bellman iteration recovered the first four margins above within 1e-10. The script checks stock conservation, symmetry, perfect common weather and no storage. Perfectly correlated shocks from equal starting stocks keep the pair equal. These cases are marked inactive even when unreachable asymmetric stocks could permit transfers.

CSV values are fractions except margins and counts. Each row gives the checkpoint average since entry. The delta is per-person service relative to the same history under saving. Moves counts transfers per pair-turn. Loss columns give shares of pairs with any member behind now or the same member behind at every checkpoint through that row. Intervals use the paired history means. The 18 environments, policies and checkpoints share random streams.
