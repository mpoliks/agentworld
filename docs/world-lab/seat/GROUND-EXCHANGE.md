# Local exchange comparison · interface draft

[Ground protocol](GROUND.md) · [Decision functions](ground_exchange.py). This is an isolated policy component pending integration with the upstream engine. Static checks only. It has no runner, privileged world access or evidence of performance. The frozen outcome stays unchanged.

Each decision returns at most one ordinary action. Run the same solo production and reserve policy for everyone. Pass one allowed mode for each separate comparison, all four for the combined policy and none for the solo control. The crew must pay the same communication and record costs.

1. **Offer.** A provider selects one locally affordable lot and one neighbour. Send the output of `advertise` by ordinary speech. Candidate amounts, terms for next-morning payment and reserve calibration must be fixed across maps before outcomes. Goods and machine IDs must come from the engine's public vocabulary.
2. **Request.** Deliver an offer only when the addressed buyer actually hears it. Reconstruct the terms from the message and sender. The buyer's `request` ranks useful lots against its own shortage, inventory and expected repayment capacity. Values are local opportunity costs in a common unit. The suffix @2 denotes that person's own estimate two days ahead. No actual future stock enters the decision.
3. **Deliver.** Require the same dated quote in the seller's own records and a matching request from its buyer. `supply` rechecks available stock. Gifts use disposable surplus. Swaps deliver before payment. Rent here means metered service from an accessible well, with the operator withdrawing then delivering the energy. This does not convey a key or ownership. Debt advances the requested good against a fifth more of that good in two days. The provider may decline.
4. **Pay.** Only a completed delivery creates a bill. Call `settle` for due bills before making new offers. Exclude the current bill from other commitments when computing free holdings. Failure to pay when due counts as delinquency even if paid later. Keep death, refusal, distance and insufficient stock visible. Never transfer through the observer.

**Adapter contract.** At most one outstanding quote per ordered pair per day. Expire each unfilled stage at the end of its designated day. Persist the parties' own dated messages and receipts through the same memory mechanism as the comparison arm. Never hand a provider the buyer's private stock, counterpart trust or identity of future survivors. A quote, request, collection, delivery or repayment advances only on a successful engine receipt and cannot be consumed twice. Recompute inventory and range after each action. If collection succeeds but handover fails, record retained stock and failed service, with no buyer bill. Count speech, travel, memory, access, work and failed attempts. Use a separate observer outside the world log.

**Limits.** The current functions assume valid local observations, a priced quotation channel, private estimates of reliability and no impersonation. They do not generate forecasts, find optimal terms, guarantee payment or implement an engine adapter. The exchange of messages itself needs liquid energy. A participant too poor to speak may still receive an unsolicited gift under the ordinary engine rules. Include that fallback in the adapter before interpreting rescue failures.

## Receipt observer at 5415c26

[ground_receipts.py](ground_receipts.py) describes the observer side of the adapter for single, direct local actions. Start a quoted order at `Receipt("quote")`. Supply the fresh slice of events for just that action and the immediate signed inventory changes in integer hundredths. The observer checks named speech and its charge, then stock changes on both sides. A refusal leaves the order unchanged. A missing event, partial transfer or inconsistent debit must interrupt scoring. Never replay a physical action to repair a receipt.

Use a separate cursor for each submitted action and consume each slice once. The caller must enforce unique orders, local range and chronological delivery. Never supply the observer's phase or inventory differences to a participant. Only locally heard messages and actual results can update private memory. A successful speech event shows dispatch, not that the recipient read it. Direct gifts without a quote, remote wires and bundled actions are outside this observer. Static review and lint only. No engine execution or evidence of comparative performance.

[Local mail adapter](ground_mail.py) parses only today's delivered direct speech using sender metadata. It accepts a request only for a matching open quote held by that seller. Pass the engine's commodity vocabulary including energy, and actual local messages in received order. The first quote per sender is retained. The adapter does not read the observer log, discover other inventories or make speech instantly readable. The harness must enforce delivery timing and remove filled orders.

## A proprietor buying construction · Static design against 84e475d

[Construction decisions](ground_work.py) use the ordinary build, say and give interfaces of [Anything](https://github.com/mpoliks/agentworld/blob/84e475d/scripts/swarm/native/anything.py#L207-L249). The initial well must already exist. Supply only machine IDs actually seen within two tiles. Estimate the gap from the participant's visible rounded reach or past reports. Never read the exact regional stock or another person's inventory. A lot of at most 7.20 raw units fits in one unaided work action even for unpractised hands. Apply the same restriction to the crew. This conservative comparison understates the possible return to expertise.

A proprietor can buy raw matter and fit it personally, or quote for an installed lot. The second choice buys the supplier's work as well as material. The supplier compares expected payment to material, alternative use of labour, fitting energy and a paid report. After a successful build, only the builder receives the exact action result. The principal acts on a delivered report, never the observer's build event. Pay in proportion to claimed delivery, rounded down to cents. Record mismatches separately. Honest reporting is a policy assumption. A report alone never counts as construction.

Allow one dated job per ordered pair. Reserve the offered fee until expiry and release that reservation only for its payment or cancellation. Stop accepting the quote after one build and close payment on a confirmed transfer. A late report or missing buyer can leave work unpaid. Count that loss even when the principal benefits. Communication requires separate turns within the day, so the harness must not skip the cost of obtaining another look. If a sequence cannot finish on the available schedule, report that constraint.

**Implication for the frozen measure.** A paid installer is still a material builder. A later wage paid out of the proprietor's personal balance is not a direct machine withdrawal. Report paid installation and owner-financed redistribution separately from direct payouts. Preserve the primary definition. Neither a high count nor a low one distinguishes ownership from teamwork by itself.

These functions are decision components only. The caller still needs a local scheduler, opportunity estimates, a comparable crew rule and private order state. No engine execution or evidence of performance.

## A voluntary crew · Matched local rule

[The crew component](ground_crew.py) offers a turn at the well instead of a fixed payment. The coordinator proposes one unused day in a repeating eight-day cycle by speaking to a nearby builder. Slot zero is the coordinator's. A builder accepts only if their own expected withdrawals, discounted for reliability, exceed the same material, work, fitting and communication test used for a contractor. These are policy assumptions. The schedule itself is supplied to scripted players and cannot count as spontaneous organization.

Use the same initial coordinator, prospective partners, location, lot, reserve, information radius, horizon for valuing output and work allowance in both arms. One controller keeps the entire schedule in the proprietor arm. In the crew arm the coordinator reserves a slot on dispatch and does not secretly reassign it after silence or death. The builder keeps the turn locally upon fitting the full lot and attempts to report it. An invitation alone pays nothing. Partial work remains a real expenditure. Nobody receives a global list of contributors or automatic access. Keep offer, build, confirmation and withdrawal outcomes separate. Charge record retention equally. Missing memories can leave slots unused.

For both arms use ordinary take actions with the same per-visit cap and buffer. A crew member must return on their own day after joining. Nobody teleports, receives a retroactive credit or gets a machine key free. Other users remain physically able to withdraw from open wells. Count actual receipts and missed opportunities. A surviving arrangement could reflect scripted compliance. A failure could reflect a rigid rota. Compare a permissive open-access rule with identical production before attributing either result to ownership.

This is a fixed team-size benchmark. Keep the primary Shared Ground outcome unchanged. Compare founder awake-days and individual net receipts separately, since a rotation distributes machine withdrawals directly while wages can arrive through another person.

## Common valuation rule for the construction comparison

[Private estimates](ground_value.py) · Prospective scripted benchmark. Hold productive opportunities fixed at the point of decision. Each participant uses their own estimates. No future realized flows, other participants' balances or observer records enter the quote.

For a proposed fitted lot let B and A be projected daily net energy before and after the lot. Value one scheduled turn per eight days at T(x) = H max(0, p min(x, cap) − v). Here H is two complete cycles by default, p is physical availability on arrival, v is the trip and forgone work per visit and cap is 30 energy. Round down once in hundredths. The same horizon applies on every date. Assume stationary output, with no credit for accumulated uncollected stocks. This is a conservative simplification for intermittent collection. The real engine still permits accumulated stocks. Display precision and weather can defeat the estimate.

- With k turns retained, a purchaser can offer up to k[T(A) − T(B)] before speech charges. A coordinator offering one turn instead gets (k − 1)T(A) − kT(B). Require a strictly positive margin after communication in either case. A coordinator who has only their own turn left cannot give it away.
- The builder compares a quoted fee or their own T(A) against the same material replacement and work opportunity cost. A replacement dig costs 0.20 plus the net energy that a local alternative gather would bring. Count whole digs and one foregone alternative for fitting. The fitting action itself and the report charge are added in the decision functions. Avoid counting them twice. Decline if the replacement yield is unknown or zero.
- For either promise, estimate reliability from the participant's own resolved commitments with that counterparty, starting at one success and one failure. Physical availability excludes breach of the promise. Keep failures of access distinct from a broken commitment. No update for a missing observation.

**Fairness check.** If k is eight, both sides agree on forecasts, access is certain and collection is free, the change in total turn value is the same under either allocation before friction. One turn lost by the coordinator is gained by the builder. Do not book the fee as social output. The comparison can turn on liquidity, trust, travel, receipt timing and errors. A cash-poor purchaser can lose even where expected value is identical. Conversely, a worker living far away can prefer immediate payment.

For later sensitivity checks vary the horizon (one or four cycles), allow accumulated collections and compare equal prior reliability against a no-default belief in both arms. Keep an unrestricted direct withdrawal policy as a separate comparator. Estimated energy is a decision heuristic. Report realized awake-days and individual flows without adding a preference for institutions. No policy has been executed. Forecast formation from observations and action scheduling remain separate implementation steps.

## Reading the well without observing future production

[Forecast component](ground_forecast.py) · For a stationary deep well, match its displayed location to a visible deep site. Use the site's depth and below-ground stock, the machine's displayed work capacity, deep rating and visible salt. A surface spring alone is insufficient. Missing, stale, locked without access or mismatched observations require abstention from this investment calculation. The player can still gather independently. Never extract an exact depth from world state. The adapter must supply a reading only for a single-purpose well with a known rating and a matching visible site.

In the default forecast, add half a display step to depth and subtract half a step from work capacity before comparing them. A 7.20-unit lot adds 0.30 to reach below the cap. A threshold visible only through rounding may change the result, so repeat later with displayed midpoints. Hold quality fixed, spread the visible stocks over the horizon, allow no replenishment and charge the operating draw per started work slot. One full work slot can lift six units using 0.30 salt. The approximation divides that salt continuously, whereas actual lifting uses discrete amounts. Deduct a common private maintenance allowance per night and price the collection trip separately. Availability estimates use only the participant's remembered visits.

This forecast may overstate supply when neighbours drain a store or wear reduces reach. It may understate supply when new deliveries or recharge replenish stocks. It prices one lot at a time. Two individually unprofitable lots could jointly cross a threshold, so a failed offer can reflect a short planning horizon or missing assurance. Report how many opportunities were declined for missing information, insufficient reach and poor projected returns separately. Do not equate any of these with evidence against cooperation.

## Matched offers · One construction opportunity at a time

[Offer interface](ground_offer.py). Hold the candidate well, material, lot and neighbour fixed before choosing the arm. Use the same coordinator observation and beliefs at a matched decision. In the cash arm quote the coordinator's expected value of one post-build turn over the planning horizon. In the rota arm offer the lowest unreserved turn other than zero. This matches the coordinator's estimated compensation at the initial decision, before message charges and rounding. It does not impose agreement on value.

At that first decision the coordinator compares eight times the increase in turn value with the projected value of the offered turn. The cash offer also needs enough liquid energy. After invitations, only the retained turns count towards the coordinator's benefit from further investment. An issued invitation can therefore dilute the incentive to make the next offer even when nobody changes their technology. Track unfilled invitations separately. Never silently assign the slot to a different person.

Pass only the delivered text and sender to the builder. Both offers use the same material replacement, work, travel and reliability rule. A builder can evaluate a fixed payment without forecasting the well, while a future turn needs an independent forecast. Report the subset with forecasts available on both sides to separate that information requirement from disagreement over price. The offer function returns an intended action. It cannot certify delivery, acceptance or installation. In particular, do not call the response function directly from the proposal without actual message delivery.

This is a fixed quotation convention, not a search for the best feasible price. A failed cash offer could reflect price choice. Compare lower and higher quotes prospectively before calling it a liquidity failure. The components remain unexecuted pending validation and scheduling.

## Timing correction before integration · Construction only

**Same-day cash settlement is impossible under the ordinary two-look budget in this draft.** In [the native loop](https://github.com/mpoliks/agentworld/blob/84e475d/scripts/swarm/native/sandbox_run.py#L121-L178) the entire round answers before actions execute. Within a batch, later actions cannot condition on earlier results. Follow-up messages are assembled during shuffled execution. A late speaker can miss the listener's next update. [Anything](https://github.com/mpoliks/agentworld/blob/84e475d/scripts/swarm/native/anything.py#L93) provides two ordinary looks. Extra looks consume machine resources.

Even in the best ordering, the offer needs look one, fitting needs look two, a truthful completion message needs look three and payment needs look four. Treating the observer's receipt as instant notification would favour the cash arm. The crew also needs three looks for a confirmed contribution. This affects our draft policies. It does not change the upstream gate scores or the frozen model endpoint.

**Replacement schedule for both construction arms.** The date in a Job or Seat always means offer day. Use one decision round on each of four consecutive mornings, without requesting extra looks. Keep unrelated subsistence actions under the same schedule in both arms. Never use a later action in a batch as a response to an earlier one.

| Day | Cash | Rota |
| --- | --- | --- |
| d | Offer and reserve fee | Invite and reserve slot |
| d+1 | Evaluate delivered offer and fit if accepted | Evaluate delivered invitation and fit if accepted |
| d+2 | Report own successful fitting | Confirm own successful fitting |
| d+3 | Pay against matching delivered report | Record confirmation and permit first scheduled collection |

For collection pass d+2 as the last excluded day. Include a lost return if the builder cannot act, lacks a record, or has left. Use the actual morning message limits and paid records. Never use an observer receipt to reconstruct a missing message. The builder reads the current day's well and values it anew. Keep the original date in any report. No conditioning offers on the experiment's last day. Report incomplete end-of-window obligations as censored. Hold the fee through day d+3, then release any unpaid reservation while recording default separately.

The ordinary exchange schedule below likewise precludes an instantaneous marketplace. Cash here denotes energy settlement after work, including two days of supplier exposure. It cannot stand in for simultaneous barter.

## Ordinary exchange schedule · Single morning decision

The issue date d stays in every message. The seller speaks on d. A buyer who actually receives that offer can request it on d+1. A seller who receives the matching request rechecks terms on d+2. The following deadlines replace same-day expiry.

| Mode | d+2 | d+3 | d+4 |
| --- | --- | --- | --- |
| Gift | Deliver | — | — |
| Swap | Deliver first good | Return second good | — |
| Metered service | Collect at well | Deliver energy | Pay |
| In-kind debt | Advance good | — | Repay with premium |

The earliest payment for a swap comes after the buyer sees delivery. It entails one night of exposure. Debt has two nights of exposure. For debt the provider estimates value four days ahead when advertising and two days ahead when delivering. The requester forecasts three days ahead. The forecast suffix counts from the current decision. A swap or service requires present means at request time and a fresh stock check at payment. A missed nonpayment stage expires the order. Late payment of an existing debt remains possible and does not erase delinquency.

The seller must remember a successful service collection locally until the next morning. A failed transfer can leave the seller with inventory. The observer checks dates and physical changes separately. Silence, expired messages and failed actions never authorize a substitute delivery. Speech-dependent gifts do not cover emergency rescue for a buyer unable to speak.
