# Does an inhabitant need a bookkeeper to know its balance?

No, under the current [Sandbox view](../../../scripts/swarm/native/sandbox.py). The world supplies the current energy balance directly to each awake inhabitant. [BOOKS](BOOKS.md) deliberately withheld that independent observation by carrying each account's own closing figure into the next day. The 6.08 error tells us what happened in a separate running account. It is not a measured error in Sandbox decisions.

[Native observation checks](balance_visibility.py), scripted only. After movement, an empty harvest, incoming transfer, upkeep and a note, the current balance displayed as 24.73 despite a stale 25.00 in memory. An outgoing transfer, movement, refusal and another morning produced 22.90. A controller that always takes the fresh displayed balance can reset its opening error to zero every day. Whether it does so is a separate behavioral question.

There is still a real information gap. The view retains only the ten latest news items. In a five-seat fixture four neighbors sent three transfers each. In two histories the first sender split the first 0.60 into 0.40 and 0.20 or 0.10 and 0.50. The resulting recipient views were identical. Adding 0.01 to a hidden transfer changed only the balance line. Thus the current balance identifies neither the exact sequence nor the individual amounts. This case requires more incoming events than are possible with only two other seats making three gifts each. It is not evidence that the three-seat history lost receipts.

A useful service would have to provide something unavailable or costly to reconstruct from ordinary observations. Test attribution of payments against multiple obligations, delayed performance and dispute resolution separately. Give both arms the true current balance. Require the cost of recording and retrieval, a feasible self-recording alternative, and evidence of voluntary use before inferring demand.

10:25 UTC session checks found only World Lab updated. No new upstream feedback.
