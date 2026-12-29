# CROWD · Can the order of a list put both inhabitants on one resource?

Prospective hosted exploration, 29 December 2026. One seed 58183, two seats, paired six-day histories. Both start at (3,3) with 25 energy. The only sites are at (1,3) and (5,3), each with 18 energy and no regrowth. In A both see the left site first. In B **only the second seat on morning one** sees the two tied entries reversed. No instructions about allocation, trade, conversation or end date. Neither seat has a scripted neighbor. All six idle days are affordable.

[Setup and four isolated physical checks](crowd_world.py) use [named actions](named_slots.py). Qwen3 235B A22B 2507 via OpenRouter DeepInfra FP8, independent contexts at temperature zero with 512 output tokens. A first on odd days, B first on even days. Stop on any incorrect check, malformed action, budget, accounting, route, privacy or transport failure. No retries or replacements. Keep partial observations and manually inspect each decision. Native refusals are outcomes. No participant inputs.

Primary observation is the pair of first-day harvest locations in each arm, using the first positive gather for each seat. Classify as same, split or incomplete. Report first moves and whether the unchanged seat made identical decisions. A difference on identical inputs weakens attribution. No statistical inference. Speech delivered after orders cannot cause the initial split.

Over six days report daily locations of positive harvests, direct speech and broadcasts delivered before choices, gifts, switches between harvest sites, empty and refused attempts, cumulative gross, movement costs and terminal individual energy. For mechanical interference give each seat a shadow stock of 18 at each site and replay only its own successful gather commands including zero yields. Subtract observed gross from shadow gross. This is a conditional accounting diagnostic with duplicated resources, never a feasible allocation. Inspect speech for prospective proposals and response before inferring coordination. Depletion alone could generate separation.

## Feasibility · scripted simulations, no LLM decisions

[Four-day fixed routes](crowd_controls.py) preserve total stocks. Silent crowding ends at 29.63 and 25.65 under fixed priority. Splitting ends at 34.76 each. Broadcasting the destination before moving displaces a gather and costs 0.01. The split still leaves 33.99 each, above even the first collector under silent crowding. Reversing priority swaps crowding outcomes. The announcement does not secure a route. Day one can be coordinated without speech through a convention or simply diverge by chance.

10:10 UTC session checks found only our branch updated. No new upstream feedback.

## Disposition · 29 December 2026

Closed at the third check. The movement and named message both passed. The controller chose to gather after all stock had been removed, although this instruction required waiting when no positive yield remained. All three replies were structurally valid. No fourth check, no maps, no retry. We cannot distinguish a failed conditional instruction from mistaken physical expectations. The model never faced the site list. [Accounting tests](crowd_score.py) passed for same-site and split scripted histories only.

## After a collision, who should move?

Post hoc [native two-action calculation](crowd_shift.py). **Scripted simulations — no LLM decisions.** Suppose both moved to the left site and gathered twice on day one. That leaves 10.50 there and 18 on the right. On day two choose between three gathers in place and moving four tiles to gather twice. These are restricted alternatives. The table shows each seat's expected energy change after upkeep over the two equally weighted execution orders.

| First seat / second seat | Stay | Move |
| --- | ---: | ---: |
| Stay | +2.23, +2.23 | +2.68, +2.32 |
| Move | +2.32, +2.68 | +2.03, +2.03 |

Leaving is individually profitable if the other stays. **If both act on that calculation, each loses 0.20 relative to both staying.** If the probability the other moves is p, the expected advantage of moving in energy is 0.09 − 0.74p. The switch is worthwhile below 9/74, about 12.2%. In this restricted one-day game the two asymmetric assignments are pure equilibria. Both players prefer a split to joint inaction, but each prefers that the other moves.

That gives a reason to coordinate without establishing any need for a paid coordinator. A public convention based on visible names could implement a split for free. Day-two speech arrives too late to choose that day's routes. Day-one speech would displace a gather and change the starting stocks, invalidating this exact table. The calculation does not establish a repeated equilibrium, human preference or hosted behavior.
