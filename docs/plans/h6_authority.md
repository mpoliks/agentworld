# When does a trading partner get to give orders?

**Scripted decision model — no LLM decisions.** This separate calculation offers the parties a choice that [Transition](transition.md) cannot identify from term hours alone. It never gives evidence that agents invented authority. See [protocol and amendments](h6_repeat_exchange.md). All amounts are illustrative units of joint output. The calculations integrate over possible outcomes, so rows are parameter combinations, not sampled worlds.

## A decision right

A buyer knows which of two actions fits each task. A supplier has an imperfect private signal. The supplier can act independently, negotiate a fresh specification with the buyer, or authorize the buyer in advance to choose the action for a block of tasks. Only the last removes the supplier's opportunity to decline the particular assignment once revealed. An open-ended trading relationship with the supplier retaining control has the same payoff as self-direction.

Each correct task earns one. The error rate e starts at .4. Fresh agreement achieves the right action for cost c. Delegation achieves the same accuracy for .02 per instruction plus one unit up front. Participation assumes transferable surplus, no credit constraint, costless enforcement, no conflict over the desired action and a feasible transfer that splits improvements over the best direct arrangement. Neither party receives a bonus for control. In a real firm bargaining over that split could itself be costly. The buyer's information advantage and cheaper instructions at high c are assumptions.

## What follows by construction

For H certain tasks with skill held fixed, the best direct loss per task is min(e,c). Delegation saves H × [min(e,c) − .02] − 1. It wins strictly when **both e and c exceed .02 + 1/H**. With no setup cost the threshold is .02. An agreement for 40 tasks requires more than .045. Zero-cost bargaining always weakly dominates because it conveys the same information. This boundary comes from the assumptions. It is not evidence that firms disappear in any actual near-zero-cost economy.

At a fixed future horizon, prior trades can only reduce the advantage of delegation if their only effect is improving the supplier's signal. [720 fixed-skill cases](h6_repeat_data/static.csv) include two learning functions, no learning and a free setup control.

## Will the parties renew?

The [sequential calculation](h6_repeat_data/dynamic.csv) starts with zero experience. One successful task adds one unit of experience regardless of organizational form. The supplier's error is .4 × 2^(−n/4), or .4/(1+n/4) in the alternative. Each grant lasts ten tasks. Setup is charged on renewal. Match survival between tasks is independent of performance. The parties compare expected future output from each available action and keep direct control on ties.

With a 100-task relationship, certain survival and c=.20, a worker whose skill stays fixed delegates all 100 tasks. With either learning curve the pair delegates the first ten only. Under exponential learning the gain from making delegation available falls from 8 to 0.503 units relative to allowing only direct arrangements. At all tested costs through .10 the parties never delegate. Since a ten-task agreement costs at least .12 per task, the lower-cost cases are mechanical checks.

## Can authority appear after direct exchange?

Exploratory extension, specified after the fixed-survival calculation. Each pair has a constant unknown chance of continuing. Surviving another transaction is information about duration. It does not improve the employer's offer or select a different partner. For a Beta(a,b) prior the next continuation probability after t survivals is (a+t)/(a+b+t). Setup is paid immediately, even when the relationship soon ends. The outside option of walking away has zero value and is weakly dominated by self-direction. No initial job is inherited.

With fixed skill, c=.20 and up to 100 tasks, all pairs begin with fresh bargaining. Among surviving pairs the optimal first grant occurs later. The probability column includes every original pair, including those that dissolve first.

| Prior | Initial expected continuation | First delegated task if still together | Fraction of starting pairs ever delegating |
|---|---:|---:|---:|
| Beta(1,1) | 50% | 8 | 12.50% |
| Beta(2,2) | 50% | 11 | 3.85% |
| Beta(1,3) | 25% | 20 | 0.065% |

The first two priors have the same mean. Greater prior concentration slows revision after surviving. For the uniform prior, only one in eight pairs reaches task eight. Comparing surviving relationships alone would hide seven eighths of the initial cohort.

**The result disappears** under either supplier learning curve, with the smaller negotiation costs tested, or when beliefs stay fixed at the initial mean. The last control faces the same survival distribution as the learner. A second control keeps actual survival constant too. Under the uniform prior with fixed skill the learner earns 4.292 expected units compared with 4.150 for frozen beliefs. There is no general progression from repeated contact to hierarchy. Expected future duration and independent competence can move the decision in opposite directions.

Exact dates are sensitive to the horizon. With Beta(2,2) the first grant moves from task 11 to 13 when the horizon increases from 100 to 120. An exit at task 98 in the uniform case leaves too few tasks for another grant. It cannot establish voluntary decentralization. The fixed-survival learning example has 90 tasks left after release and avoids this problem.

## Checks and files

[Duration results](h6_repeat_data/duration.csv) report first grant and subsequent exit probabilities by task, unconditional on survival. Mode learn updates, frozen uses the initial mean policy on the same heterogeneous cohort, constant also fixes survival. The solver allows at most one authority relation at a time between two parties. It cannot explain whole firms, ownership, sanctions or chains of command.

[Fixed survival](../../scripts/astra/delegation.py) uses a ten-step recursion, independently checked against a one-step countdown for all 135 cases. [Duration learning](../../scripts/astra/duration.py) combines backward induction with forward probability accounting. An independent [rational arithmetic check](../../scripts/astra/duration_check.py) calculates the expected gain of placing a ten-task block at each date, then chooses disjoint blocks. It agrees on timing, value and probability in [21 horizon checks](h6_repeat_data/horizons.csv) for the constant-skill case. The extra horizons and frozen-belief evaluation are sensitivity checks.

From the branch root, use a fresh directory.

```sh
d=$(mktemp -d)
python -m scripts.astra.delegation "$d/data"
python -m scripts.astra.duration "$d/data/duration.csv"
python -m scripts.astra.duration_check "$d/data/horizons.csv"
for name in static dynamic duration horizons; do
  cmp "$d/data/$name.csv" "docs/plans/h6_repeat_data/$name.csv" || exit 1
done
```
