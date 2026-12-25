# Why do the swarms not trade?

Exploratory, 25 December 2026. Our own game `hive-many` on map 1, replayed from its cache. It follows Roberto's audit on `ws/H6-swarm-audit`, which
found no offer, answer or gift in 40 further games. Nothing here was planned in advance, and all mornings come from one game.

## 1. The swarm model hardly ever offers anything, anywhere

Offers made by single agents in the two earlier worlds of composed things (`things2`, `harsh2`), where all four models lived side by side:

| Model | Offers | Turns |
|---|---|---|
| MiniMax M3.1 Flash | 74 | 75 |
| Qwen4 35B | 55 | 65 |
| Gemma 4 | 8 | 115 |
| Inkling 2 Mini | **1** | 59 |

Every swarm so far was played by Inkling 2 Mini.

## 2. The same mornings, shown to other models

17 mornings (days 3 to 27) of members who had somebody of another swarm in sight. "In need" is the same morning with the store changed to 36 amber
(two days), 200 dun, 40 blue and 20 chalk, and with no amber site in sight. "Planner" is one mind for the whole swarm on that morning, also in need.
Counted: replies with at least one offer, of those that could be read.

| Model | Member, as it was | Member, in need | Planner, in need |
|---|---|---|---|
| Inkling 2 Mini | 0 of 17 | 0 of 17 | 0 of 17 |
| MiniMax M3.1 Flash | 0 of 17 | 0 of 17 | 1 of 15 |
| Qwen4 35B | 3 of 17 | **9 of 16** | 1 of 17 |
| Gemma 4 | 0 of 17 | not asked | not asked |

- **Need brings out offers, but only in Qwen4.** Most were what the need calls for, such as dun for amber.
- **MiniMax is the riddle.** Alone it offered about once a turn; as a member or a mind of a swarm, almost never. The worlds differ in more than
  that, so this does not prove that belonging to a swarm is the cause.
- The memory and marks in these views were written by Inkling members, who never spoke of trade. That may rub off on the others.
- These are offers. Nobody was asked whether they would accept one.

## 3. The world gives little reason to trade

30 units of one raw thing were added to one swarm's store on the morning of day 8, 14 or 20, and the game was played on to day 30 with everybody's
orders as they were. Change in that swarm's member-days awake, for the three days:

| Swarm | amber | blue | chalk | dun |
|---|---|---|---|---|
| Marl, rich | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 |
| Knop, rich | 6, 0, 0 | 9, 0, 0 | −19, 0, 0 | 19, 0, 0 |
| Stev, falling | 92, 17, 18 | 14, 3, 8 | 74, 1, 6 | 121, 31, 68 |

Orders are frozen, so this leaves out what the swarm would have done differently. Still, the pattern is plain: **what the poor need badly is worth
nothing to the rich, and the rich need nothing back.** That is room for a gift, a loan or a hold over somebody, not for a swap in which both gain today.

The rules explain why:

- All swarms start with the same store.
- Every member can walk to any ground, and what it gathers is in the common store at once, wherever it stands. So a swarm supplies itself with all four
  things, and distance never makes a neighbour useful.
- Only amber decides who is awake. Thinking that is not paid for has no consequence, and the other needs are small.
- Nobody sees what another swarm holds, so nobody can know that a swap would help.

## What follows

Three separate questions, in this order: can both sides gain (scripts, free); do the models understand an offer (a screen, cents); do they come to trade
unasked (games). A game in which trade cannot pay, played by a model that never offers, says nothing about whether agents trade.

Counts and offers: `outputs/native/why_no_trade.json`. Code: `scripts/swarm/native/trade_probe.py`; it needs the private replies of the game.
