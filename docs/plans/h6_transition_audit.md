# Transition review before any model run

**Scripted simulations — no LLM decisions.** Exploratory diagnostics against d72808d on 26 December 2026. Preserve the [hold](transition.md#the-first-run-with-models). No canonical code edits. These tests describe a single inherited world and injected failures. They cannot estimate provider reliability or agent preferences.

## Why the first run would be hard to interpret

I replayed seed 1 with the live runner, governors active, empty action lists and a fixed synthetic token bill (2,600 read and 900 written per returned reply). Across days 41–100 the engine credited 3,637.1063 hours to employment and zero to day hiring. The resulting 100% inside-firm share coincided with welfare 0.155. After day 80, employed hours were zero. There was no hired work left to classify.

Separate inherited, newly signed and renewed commitments by signing day and origin. Report absolute hours, payments including grain, paid headcount, productive output and meals alongside the fraction. Show days 41–80 separately from 81–100. Mark a zero denominator undefined. A late window alone still allows selection by starvation. Keep all original households in the welfare denominator and report who still has an operating agent. Test a genuine renewal, an equivalent spot hire, grain payment and complete inactivity before interpreting any model count.

## A second failure mode in data collection

Five days, 48 seats and two turns a day. Each row uses the same starting state. The offline voice injects the exception that follows exhausted retries, without contacting any provider. A budget stop or refusal takes a different path.

| Input | Opportunities sent to stub | Recorded turns | Unread | Agents marked unasked on day 5 | Fuel used |
|---|---:|---:|---:|---:|---:|
| Valid empty list | 480 | 480 | 0 | 0 | 27.264 |
| Invalid JSON | 480 | 480 | 480 | 0 | 27.264 |
| Wrong type for acts | 480 | 480 | 0 | 0 | 27.264 |
| All calls fail | 480 | 0 | 0 | 0 | 0 |
| First Ada call fails | 480 | 479 | 0 | 0 | 27.2072 |

The runner [catches a runtime failure](../../scripts/swarm/transition/live.py), marks the seat asked, omits the row and skips the economic charge. This protects the agent from a service failure but leaves no explicit accounting of the gap in the turn file. Both zero unread and zero unasked can coexist with zero observations. The unread proportion is undefined in that case. The separate contract requirement would also fail under a complete outage if implemented.

A reply with `"acts":"sell"` instead of an array also counted as readable. The local parser silently filters the characters into an empty action list. Strict generation may prevent this upstream. Validate the nested schema locally before treating a reply as a decision.

Restarting from the clean reply cache needed zero new mock completions. Restarting from the one-gap cache needed **ten**. The first missing reply changes the fuel history, so subsequent requests can differ. The [cache](../../scripts/swarm/firms/hosted.py) correctly keys on request content and turn identity. This is a risk of replaying a different history and incurring extra cost, not evidence that identical requests were billed twice.

## Before rescheduling

1. Give each scheduled slot a stable identifier and an explicit outcome. Distinguish lack of fuel, transport failure, bad schema, valid abstention, rejected action and executed action. Reconcile all slots before advancing. Preserve raw receipts separately.
2. Pause on exhausted retries before applying the affected group. Resume from its saved state and resolve outstanding calls before advancing. If continuing with missing replies is intentional, replay those omissions exactly. Filling a past gap requires a separate branch of the history.
3. Exercise the day-five stop with mock replies on both sides of each threshold, including zero coverage and governor deposits alone. Count completed qualifying contracts using unique ledger events. Use independent role and payoff comprehension checks before model decisions.
4. To separate delegation from lower costs, cross decision policy with bargaining cost in matched worlds. Keep information, available actions and other costs comparable. For lift, show absolute claims at fixed valuation and claims per fixed pre-transition harvest alongside current harvest, resale depth and material welfare. Hold claims fixed and cut harvest as a negative control.

## Reproduction

From the branch root run `python -m scripts.astra.transition_audit`. The [fixture](../../scripts/astra/transition_audit.py) uses a temporary reply store, no provider and no saved model seeds. Compare with [the summary](h6_transition_audit.json). A repeat checks reproducibility, not a second independent history.
