# Does the price of thinking change how agents deal with each other? Eight maps, two prices

*Proposal, 1 January 2027. Nothing of it has been started. It is fixed as soon as Marek says go, and before any of the maps is played.*

## The question

Firms exist, says Coase, because dealing with strangers is costly. In this world an agent pays for dealing mostly by thinking: on map 1650 that took 45% of all the energy that was used, more than staying awake or digging. So: **when thinking costs a quarter, do agents deal more, and with whom?** With ever new partners, as in an open market? Or again and again with the same ones, as where a firm or a middleman holds things together?

## Why the plan we had cannot answer it

[phase2_coase.md](phase2_coase.md) wanted three maps, 50 days each, and one main number: machines that paid out to at least two of those who built them.

- **That number was 0 in both worlds that ran for 30 days** (1650 and 1751). If it is 0 at both prices, nothing has been learned.
- **Three maps are too few.** Even if all three point the same way, that happens by luck one time in four. With fewer than six maps, no result can be rarer than one in twenty.
- **Two runs of the same world differ a lot.** On map 1752, three days gave one swapping pair the first time and nine the second, at the same price.

## What we do

| | |
|---|---|
| Maps | 1753 to 1760. None has been played. The places of the relays on 1753 were printed once while the engine was built. |
| Worlds on each map | two: thinking at its usual price, and at a quarter of it. The same 50 agents with the same models in the same places, started at the same time. |
| Days | 20. By then 54 and 40 different pairs had traded on maps 1650 and 1751; by day 30 it was 64 and 44. Most of what comes about has begun by day 20, and every world can be carried on later from where it stopped. |
| Rules | as on map 1752b: crews with relays, and walks that take their time. Nothing is changed while the eight maps are played. |

## The two numbers, fixed beforehand

Both are counted by `price_compare.py` from the history alone. A swap is matter for energy between two agents. A pair is one supplier and one buyer.

1. **How many different pairs have swapped by day 20.** This is the main number. For each map: how many times as many at a quarter of the price.
2. **How much of the trade is with somebody one has traded with before.** The share of swaps that are not the first between the two: 49% on map 1650 and 41% on map 1751.

The chance is worked out exactly, by swapping the two prices within each map in every possible way. We call a difference found if that gives at most 5%. The second number is told with its chance too, but only the first one decides.

| What we may see | How we read it |
|---|---|
| more pairs, less of it with the same partners | cheap thinking opens the market: the direction of Coase's question |
| more pairs, and more of it with the same partners | cheap thinking builds lasting ties on top: closer to what Marek calls lift |
| fewer pairs | agents get by on their own when thinking is cheap |
| no difference found | the price of thinking is not what holds trade back, or its effect is smaller than we can see |

**What eight maps can see.** Going by how far the two finished worlds lie apart, and by a cautious guess that is half as much again, a doubling is found in 73% to 97% of cases, and half as much again in 33% to 63%. Six maps would find a doubling in 41% to 74%. These guesses rest on two worlds, which had no relays.

## In two steps

1. **Maps 1753 and 1754, both prices, 20 days.** After day 3 each world has to pass the gate of phase2_coase.md. After day 20 we look only at whether there is enough to count: in the middle of the four worlds at least 10 pairs. `price_compare.py --blind` says that without telling which price a world had. Nobody compares the prices before all maps are played.
2. **If there is enough, maps 1755 to 1760.** If not, we stop, and say so.

A world that fails the gate is stopped and told, its map is left out, and the next map (1761, 1762 and so on) takes its place at both prices. A world that reaches its spending stop is paused and not counted until it has been played to day 20.

## Told as well, and not decisive

Mixes completed at relays, and how many of them by several agents; machines with several builders, and the main number of the old plan; owners of machines who buy from others; loans and debts that are named; force; how many are awake; how much energy went into thinking. And what came about in each world that no list foresaw.

## What this cannot show

- **Cheaper thinking also leaves agents richer.** A difference may come from the energy they save and not from dealing being easier. If we find one, the next test gives the saved energy back as a fixed morning cost. If we find none, we need not pay for that test.
- Twenty days are short for credit and for firms that outlive their founder. Worlds that look promising can be carried on.
- It is a mix of six models. Another mix may act differently.

## What it replaces

If Marek agrees, this takes the place of sections 4 and 6 of phase2_coase.md. Its gate stays as it is.
