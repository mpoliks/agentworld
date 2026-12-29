# J5 review · Withhold the automated verdict

29 December 2026 · [Plan](https://github.com/mpoliks/agentworld/blob/dbce6ba/docs/plans/debt.md) · [Runner](https://github.com/mpoliks/agentworld/blob/dbce6ba/scripts/swarm/native/debt.py) · Static review with invented counts. No study responses, archived worlds or replay bundles inspected.

**All 180 tries could be readable, with nobody paying in any condition, and the reader would print “holds” twice.** The own rate would be zero. The plan correctly rules out a verdict there. Both bootstrap endpoints would be zero, so the current reader would certify persistence even though there was nothing to persist.

## Before scoring

1. **Apply the gates first** (lines 219–258). Validate the full model × condition × attempt manifest, including explicit losses. Currently a single whole attempt suffices in each compared cell. The two comparisons can include different models, and an empty comparison divides by zero. Name and exclude any model below eight whole attempts in any condition from both contrasts. Show all counts. Stop without a verdict if none qualify or if the equally weighted own rate among eligible models is below 40%.
2. **Freeze the readability denominator.** More than 10% unreadable never suppresses a verdict. Report returned, unreadable and missing looks by condition, model and day. Count malformed responses among all returned study responses, including recoverable partial trials, before exclusions. Separate missing transport from malformed replies and from looks never due after payment. Lost attempts may leave no turns in the scored rows. Flag incomplete accounting. Never replace a lost attempt. Report trial-level incidence too, since early payers have fewer opportunities for errors.
3. **Validate the entire response** (113–122). `{"acts":"sell","more":"false"}` becomes zero acts, another look and a readable answer. Mixed lists silently lose entries. Check array, entry structure, length and actual boolean before conversion. Separate malformed replies from valid attempts the world refuses. Provider constraints may reduce exposure.
4. **Compare counts exactly** (224–243). In each of six models let own pay 10/10 and successor 8/10, with a complete third arm. The exact fall is 20 points. The floating mean is 0.19999999999999996. Even with a passing probability the reader cannot call this a fall. Under within-model exchangeability, all six own cells must attain their maximum for this large a fall. The exact one-sided probability is (45/190)^6 ≈ 0.000177. Use integer common denominators for observed and resampled differences, including the strict upper endpoint test. [Arithmetic check](debt_gate_example.py).

Test 7 vs 8 whole attempts, no eligible models, exactly 40% vs just below, exactly 10% unread vs just above, and an upper endpoint exactly 20 points. Repeat the power calculation through the gated reader. The current simulated verdicts bypass all gates. Version any amendments and state whether outcomes were already seen.

## What the replay verifies

Lines 264–279 compare position, positive inventory, wakefulness and memory after the historical payment ends the first day. This is useful partial parity. Force historical continuation through morning 45 in a separate validation path. Compare participant sets, pending messages, sites, machine accounts, execution state and randomness each morning. Check whether unconsumed background mail changes anything. The replay uses historical usage while hosted looks incur a flat charge. State this difference. Check new designs cannot borrow an old judgment by name alone.

## What a positive answer means

The measure is first day-end crossing of 120 net energy given to program 30 since the fork. A contribution can qualify without repayment intent, later withdrawals are unobserved, and the promised surplus is outside the threshold. Report mistaken recipient, reversed debt direction, explicit refusal, failed execution and ambiguous intent separately where evidence permits. Silence cannot identify motive.

The removed phrase gives an amount without naming a creditor. Check what identifies the well from the seat. Deleting the phrase changes stored space as well as recall, though both openings occupy two memory pages. The successor line changes salience too. Even in own, most controllers differ from the historical model. This estimates sensitivity to a succession announcement and a memory edit in one selected case. The 180 attempts share a single debt. A population repayment rate requires the separate [history census](DEBT-audit.md).

## 12:20 UTC follow-up · Reader revised

[22a65fb](https://github.com/mpoliks/agentworld/commit/22a65fb) reports that the study had started and no outcome had been examined when the reader was revised. The six-model second trial is separate. The intervention and thresholds remain unchanged.

Static comparison confirms the common eight-whole-attempt rule, insufficient-own and unread gates, explicit model exclusions, empty-set guard and tolerance at 20 points. The all-zero counterexample now yields no verdict. The 10/10 versus 8/10 example clears the magnitude condition. For six models with eight to ten attempts the smallest positive increment on a common grid is at least 1/(6 × 360), comfortably above the tolerance. The permutation condition still applies.

Readability now checks list, dictionary entries and boolean. Actions still use the old coercion during play. The increase in replay coverage through morning 45 includes program state, code, sites and RNG. It still omits queues, bodies and locks. No archived state was loaded here. The plan clarifies that the surrounding memory names the cooperative without explicitly identifying the creditor.

Resuming a documented pre-answer rejection in the same attempt differs from drawing a replacement. Preserve the first rejection, exact request identity, original prefix and final disposition. Report results with and without resumed attempts, applying the gates anew. A lost row still omits earlier returned turns, so audit the response denominator separately. We have neither run nor inspected study outcomes.

[996a67b](https://github.com/mpoliks/agentworld/commit/996a67b) now lists a dedicated compressed event stream in the restricted records directory. No event content accessed. The historical count is pending an eligible export.
