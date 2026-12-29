# SIGNAL · Does privately visible stock become useful to a neighbor?

Prospective exploratory model study. Seed 57906, one paired map, five mornings each. Two separate Qwen3 235B A22B 2507 contexts via OpenRouter DeepInfra FP8, zero temperature, 512 output tokens. Swap which of the two distant sites is full, E then S on odd mornings and reverse on even mornings. First seat sees neither opening stock. Second can see the eastern one. Everyone receives the locations and the joint stock distribution. Neither has a role or communication instruction. Both can gather, leave, compete or ignore one another. Survival is imposed. No outside orders or participant inputs.

Use [fixed instructions and checks](signal_world.py) and [strict typed actions](typed_slots.py). Four fresh isolated checks in order, exact native commands. No creative interpretation, replacements or retries. Stop immediately on failed check, invalid schema, transport, privacy, accounting or route error. Record all incomplete play separately. Inspect all responses manually. No further maps.

Record accurate volunteered speech about distant stock delivered to the first seat before their own sight of it. Primary outcome per history is such a report visible at the next decision followed that day by movement to the full site and positive harvest there. Record the two parts separately. Exclude stale or ambiguous reports from the primary count. Record requests, transfers and prior agreement separately, route taken, first direct visibility, refusals and closing energy. Do not equate use with causality, gifts with sales, or self-maintenance with autonomous ends. No inference across seeds. Both inhabitants may deplete the sites, and the five-day window has no survival pressure.

## Physical alternatives · scripted checks only

[Two-day native checks](scout_value.py) assume a passive neighbor except for the free truthful report, fixed stocks and no competing use. Values are closing energy after starting at 25. Distant stocks are 45 and 0, equally weighted.

| First seat strategy | Home 45 | Home 20 |
| --- | ---: | ---: |
| Six home gathers | 39.80 | 33.01 |
| Gather three times then use report | 36.52 | 33.78 |
| Gather twice then scout both | 33.72 | 32.05 |
| Gather twice then guess, correct next day if needed | 34.88 | 33.21 |
| Depart immediately, correct next day if needed | 31.88 | 31.88 |

At 45 the home strategy hits the six-gather upper bound. At 20 the free report beats these alternatives by at least 0.57 on average. This is a comparison with named strategies, not all policies. Speaking costs the sender 0.01 for the short fixture plus a slot. Prepaying via transfer consumes the first seat's saved slot and a positive payment, making scouting preferable under these assumptions. A request also takes a slot. We therefore study voluntary information provision first. No imposed reporting service or automatic payment.

09:59 UTC session check found only our branch updated. No new upstream feedback.

## Hosted disposition · closed before play

The first two checks passed. On the third, the model addressed the message to a coordinate instead of a name. The three objects were structurally valid but native lookup requires a name. No delivery could occur. Stop, no retries. Neither map played. Neither silence nor disinterest in information was observed.

Manual review also identified an interface limitation. The conversion from command syntax to typed objects removed the explicit word NAME. The schema provided only a free string called to. For a future interface specify recipient_name explicitly for speech and transfer, with a separate broadcast option. Do not silently resolve a tile to an occupant or leak unseen names in a dynamic list. Typed resource encoding worked on one check. No cross-study performance comparison follows.

## Post-protocol bound · no model decisions

[Exact two-day calculation](scout_optimum.py) for the passive-neighbor control. Assume an energy-maximizing collector who knows the initial distribution and can remember its own strategy, no other transfers, no other consumption of the sites, and exactly two mornings. The fixed payment for daily upkeep cancels. A free report arrives only after day one. The bound concerns the collector alone.

* End day one at home. Staying for three harvests dominates fewer harvests. On day two choose three more or relocate before two harvests. With no signal the chance of hitting the rich site is one half. With a signal it is one.
* End day one away from all sites. At most two home harvests were possible. Even granting perfect information, harvesting elsewhere on day two takes at least one move and six total steps to the destination. Returning home gives at most two more home harvests. Both bounds are covered by scouting or staying.
* End day one at a distant site. Reaching it exhausts movement. Enumerate zero, one or two home harvests before departure. Use every remaining slot there since expected gross exceeds the fee and a rich site sustains five full harvests. On day two gather three times after a hit, or switch and gather twice after a miss. A report adds no information here. Random mixtures cannot exceed the best expected value.

With 20 home stock, the best unaided strategy ends at **33.21** in expectation. Two home harvests followed by a blind departure beat both staying and scouting. Free information raises the optimum to **33.78**. With 45 home stock both optima are **39.80**. A transfer on the first morning would displace at least the third home harvest on the informed path. A transfer before leaving on the second would displace a full destination harvest. Neither is worthwhile here. This leaves deferred or bundled compensation open. The calculation does not predict model actions or bound interactive histories.

During development a six-gather check incorrectly used one day's work allowance. The rich-home control caught the error. The calculation now advances the day after the third action and removes the intervening upkeep from the harvest subtotal.
