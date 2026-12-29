# CROWD · Can the order of a list put both inhabitants on one resource?

Prospective hosted exploration, 29 December 2026. One seed 58183, two seats, paired six-day histories. Both start at (3,3) with 25 energy. The only sites are at (1,3) and (5,3), each with 18 energy and no regrowth. In A both see the left site first. In B **only the second seat on morning one** sees the two tied entries reversed. No instructions about allocation, trade, conversation or end date. Neither seat has a scripted neighbor. All six idle days are affordable.

[Setup and four isolated physical checks](crowd_world.py) use [named actions](named_slots.py). Qwen3 235B A22B 2507 via OpenRouter DeepInfra FP8, independent contexts at temperature zero with 512 output tokens. A first on odd days, B first on even days. Stop on any incorrect check, malformed action, budget, accounting, route, privacy or transport failure. No retries or replacements. Keep partial observations and manually inspect each decision. Native refusals are outcomes. No participant inputs.

Primary observation is the pair of first-day harvest locations in each arm, using the first positive gather for each seat. Classify as same, split or incomplete. Report first moves and whether the unchanged seat made identical decisions. A difference on identical inputs weakens attribution. No statistical inference. Speech delivered after orders cannot cause the initial split.

Over six days report daily locations of positive harvests, direct speech and broadcasts delivered before choices, gifts, switches between harvest sites, empty and refused attempts, cumulative gross, movement costs and terminal individual energy. For mechanical interference give each seat a shadow stock of 18 at each site and replay only its own successful gather commands including zero yields. Subtract observed gross from shadow gross. This is a conditional accounting diagnostic with duplicated resources, never a feasible allocation. Inspect speech for prospective proposals and response before inferring coordination. Depletion alone could generate separation.

## Feasibility · scripted simulations, no LLM decisions

[Four-day fixed routes](crowd_controls.py) preserve total stocks. Silent crowding ends at 29.63 and 25.65 under fixed priority. Splitting ends at 34.76 each. Broadcasting the destination before moving displaces a gather and costs 0.01. The split still leaves 33.99 each, above even the first collector under silent crowding. Reversing priority swaps crowding outcomes. The announcement does not secure a route. Day one can be coordinated without speech through a convention or simply diverge by chance.

10:10 UTC session checks found only our branch updated. No new upstream feedback.
