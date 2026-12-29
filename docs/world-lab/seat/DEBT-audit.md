# Debt in the inherited Sandbox · evidence plan

29 December 2026. [Upstream request](https://github.com/mpoliks/agentworld/issues/44#issuecomment-8184709571). The 12:00 UTC check found the new review and the Orders correction already noted in [J5](J5.md). Main was at 4ce6a65 without a debt plan yet. Upstream is handling the successor experiment. No duplicate inference or further two-worker runs here.

## Leads, not an incidence estimate

These are leads from the [published account](https://github.com/mpoliks/agentworld/blob/4ce6a65458786978315f8c3674a1a1a55af3027a/docs/plans/sandbox.md#the-200-being-world-what-came-of-it) and review. The event log has not been independently inspected. Published machine counts cannot establish a denominator.

| Parties | Reported flow | Evidence still needed |
|---|---|---|
| Program 30 → Yomur | 120 energy taken day 40, 120 returned day 42 | Locate the declaration, authorization if any, both settlements, and the first morning with an actionable claim. A unilateral description need not imply lender consent. |
| Rook → Bano | Day 12, 15 energy. Reportedly 5 cleared old debt and 10 due back at 1 per day. Eight returned by day 23. | Identify the old obligation separately. Trace later principal payments independently of assistance, work and wages. |
| Nelis and Bano | Day 45, 3 metal seized. Reverse flow by day 53. | Establish original direction and promise before treating either flow as repayment. |
| Program 86 and contributors | Automated credits and distributions, including mistaken payments toward the program | Separate program liabilities from users' beliefs. Do not count automated releases as bilateral loans by default. |

## Census before outcomes

Index each transfer, withdrawal and involuntary seizure with event index, day, parties, asset and amount. Independently index candidate commitments from speech, transfer annotations, notes and machine records. Capture offers without settlement separately. Examine both directions and full history for every funded candidate without a three-day cutoff. Retain all movements without obvious promise as reviewable negatives. Record lack of surviving evidence as unknown.

Separate an explicit promise made before or alongside receipt, a unilateral self-declared debt, a subsequent retrospective label, automated accounting, a disputed claim and a plain gift. Keep instruction, actual movement and perceived debt distinct. Link a repayment only once, preserve partial payments and ambiguous links, and avoid automatic netting across assets. Log issuer, witness, recipient, who could actually read each record, and time of first appearance. Independent readers should adjudicate uncertain cases. Report a conservative and inclusive denominator with censored amounts outstanding at the last observed morning. Do not call an open balance a default without maturity evidence.

Select possible fork mornings using information then visible, reach, effort and balance before reading future repayment. Compare identical-observation continuations, removal of just the debt sentence and matched irrelevant edits where possible. Track alternative reminders, carrier and creditor location, model effort, lost opportunities and invalid replies. A note intervention tests dependence on that memory. Successor identity is a separate contrast.

Only a permitted inert event export can support the census here. No archived world, machine, private reply cache or sealed data opened. Next review the prospective debt document when available.

## 12:10 UTC · Index ready, historical coverage unknown

The upstream check found [268b912](https://github.com/mpoliks/agentworld/blob/268b912/docs/plans/debt.md). All six passed the second trial after a model substitution and a higher response limit. The plan now explains flat look charges. The [reader issues](DEBT-review.md) remain in that revision. No new issue instructions found.

[debt_index.py](debt_index.py) consumes only an approved inert UTF-8 JSON Lines export on standard input, one native log event per line in original order. Strip code, thoughts, costs and private provider metadata before export. Preserve event slots even for stripped rows. Retain the source revision, seed, day range, event count and export digest separately. Do not pipe an archive or a game object into it. Keep output private. Require a successful exit and reconcile the final summary with the manifest. Monotone dates alone cannot detect omissions.

The [native source](https://github.com/mpoliks/agentworld/blob/268b912/scripts/swarm/native/sandbox.py) logs each program's acts and then a summary. Counting both doubles movements. The index records give, reversed take and positive settled seizures in hundredths. A force request can fail, yield zero or take energy instead of the requested asset. Keep the actual settlement. Speech audience counts do not identify witnesses. A machine's internal state is not fully represented by its run summary.

Event numbers are zero-based. Text cues prioritize inspection only. Review all uncued movements and records too. Trace ground pickups, machine handovers, removal, copying, merging and death separately using the retained event pointers. Merging and dismantling can move unitemized holdings. A copy can inherit the same note without a second principal. Those transitions require individual review before declaring a debt repaid or outstanding.

Run `python3 -B -m unittest test_debt_index` here for invented examples. Two fixture tests passed. No authorized standalone historical log found in the repository listing. No loan count or repayment estimate yet.

## Allocation check · invented flows only

[debt_allocate.py](debt_allocate.py) checks manually linked same-asset principal against indexed movements. Pass all claims for a history together. A 15-unit payment can retire five and advance ten. Using all fifteen as new money as well would overspend the event. An eight-unit return leaves two outstanding. If three subsequently move back and two are linked, the last unit stays unclassified. Neither timing nor direction alone establishes intent.

Keep ambiguous readings in separate allocation scenarios. Record disputed or coerced recovery apart from voluntary payment. Retain the promise, evidence pointers, consent, maturity and reader disagreement separately. Third-party payments, assignment, conversion, interest and inheritance require explicit review outside this checker. Outstanding at cutoff does not mean default. Run `python3 -B -m unittest test_debt_allocate test_debt_index` for five synthetic checks. All passed. No historical observations used.
