# What does another look buy?

Prospective engineering comparison after [the feedback audit](FEEDBACK.md). Scripted uncertainty only. A second look is valuable only when different observed outcomes justify different continuations. Test the value of the information separately from the advantage of extra slots or a change in execution priority.

Use two seats at the same energy site, another energy site two tiles away and no movement surcharge. The focal seat gathers once. Its neighbor either gathers once or waits with equal weight. Both execution orders are equally weighted, independent of the neighbor decision. The neighbor waits in both remaining slots. Compare the same two-stage timing and the same three slot limit throughout. The only fresh observation is the focal result, balance, work remaining and position. Never condition on the neighbor's unobserved decision, processing order or current site stock. A first mover's report may already be stale.

Enumerate continuations with waiting, gathering and movement between the two sites. Use the best fixed tail as baseline, the best tail per distinguishable own observation as treatment and the best per hidden state as an unattainable information bound. Exclude transfers, messages, notes and off-route moves for this short calculation. Add full and empty site controls. Report the gross value, the largest affordable extra fee, and the difference from perfect information. Optimize seat-held energy after upkeep, report remaining site stock separately, and identify ties. No claim about behavior until a separately qualified controller actually chooses.

Freeze site amounts and counterfactual checks before evaluating. If the gross value is zero, retain it. Do not select favorable opening stocks after seeing results.

Use seed 59240 with home stock 1.80 and alternative 0.80. Controls set both stocks to 45.00 or both to zero. Growth is zero. Start each seat at 25.00. Verify all branches through native settlement, compare no-charge and 0.20-charge observations, and confirm the same observation never receives two different treatment tails. No hosted calls.

## Results · scripted simulations, no LLM decisions

**Own-action feedback was worth zero in all three frozen cases.** The [native calculation](feedback_value.py) evaluated nine continuations for each of four equally weighted states, at zero and 0.20 extra charge to the focal seat. Each distinct observation receives one fixed continuation. Movement means switching sites. A separate hand calculation agreed.

| Opening stocks | Best blind and observed actions | Closing energy, free | Closing energy, fee | Perfect information, free |
| --- | --- | ---: | ---: | ---: |
| 1.80 and 0.80 | Move, gather | 25.105 | 24.905 | 25.195 |
| 45 and 45 | Gather twice | 32.40 | 32.20 | 32.40 |
| 0 and 0 | Wait twice | 23.80 | 23.60 | 23.80 |

The largest fee that breaks even is zero. Closing balances are expectations after upkeep. The control sites retain 34.50 and 45.00 in the full case and zero each in the empty case. The main case retains 0.51 and zero on average. With perfect information that becomes 0.10 and 0.40.

A first harvest of 0.88 reports 0.92 left. The neighbor might still have gathered before the next decision. Of the three equally weighted cases giving this receipt, two leave a further home gather worth 0.62 net and one makes it lose 0.10. The average is 0.38. Moving and gathering instead nets 0.44. The other possible receipt, 0.82, also favors moving. A report of what happened is accurate but can already be stale.

Knowing the neighbor's action would add 0.09 in expectation. When the neighbor waited, a single further home gather wins, with either placement of the unused slot equally good. Otherwise move and gather. No other optimal ties occurred. This calculation holds the first action fixed and does not model an agent learning to use feedback.

## Additional analysis after the result

Keep both stocks and all actions fixed. Let q be the probability the neighbor gathers, still independent of order. Relative to moving and gathering, one more home harvest gains 0.18 if the neighbor waits and loses 0.54 otherwise. Blindly staying therefore gains 0.18 − 0.72q. Staying only after the 0.88 receipt avoids half the adverse cases, giving 0.18 − 0.45q before choosing whether to use that policy.

The gross value of feedback is the positive part of the second expression minus the positive part of the first. It peaks at 0.0675 when q is 0.25, and is zero for q at least 0.40. Even perfect information peaks at 0.135. The 0.20 fee never pays in this family. [Arithmetic cross-check](feedback_prior.py) used the same four native outcomes at 101 weights. This sensitivity calculation was not preregistered.

10:45 UTC session check found only our branch updated. No new upstream feedback.
