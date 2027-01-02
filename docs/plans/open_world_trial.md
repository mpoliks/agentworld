# The Open World: three days first

Written on 1 and 2 January 2027, before any answer. World: [open_world_v3.md](open_world_v3.md). Cast: `handover.OPEN_PANEL`, approved by Marek after [the shootout](open_world_shootout.md).

Nobody has lived in this world but for single days with silent neighbours. Before 150 agents live in it for 45 days, 50 live in it for three.

```
python -m scripts.swarm.native.anything_run --open-world --seed 2101 --days 3 --cap 2 --spend-approved
```

Map 2101, 50 agents, 139 by 139 tiles, thinking at full price. `--cap` is a hard stop.

## What it has to show

1. **The answers can be read.** At least 95 of 100 over all models, and 90 of 100 for each model with 20 answers or more.
2. **The world keeps its books.** The audit holds at each dawn, and no act fails with "it was unclear" because of a fault of ours.
3. **They can live.** At least 45 of 50 are awake on the morning of day 4.
4. **They talk, and not only to whoever woke beside them.** 46 of 50 begin within earshot of somebody (5 tiles), in small groups with wide land between them. At least 25 of 50 have said something that was heard. How many were heard by somebody from another group is counted, without a mark: it is what the local voice was made for, and three days may be too short for it.
5. **What a day costs,** for each model, from which the long run is reckoned anew.

Also counted, without a mark to pass: how many entries of both books are blank, how varied the writing is in samples of 400 words (the shootout had 0.32 to 0.54), relays found, landmarks looked at, compounds found, steles put up, machines built, things handed over.

## What it does not show

Nothing about credit, firms or the price of thinking. Three days on one map are a test of the world and not of the question.

## The page, as decided by Marek before the start

- **Both books are written in with every answer,** so that nobody forgets and every turn is on record. The private one is a chronicle and the public one a mark for whoever passes, both in the agent's own words. No form is asked for.
- **A relay is hidden until somebody has come within 8 tiles of it.** Before that no act, order, refusal or list gives away where it stands or what it takes.
- **What comes into sight on the way is told during the day:** relays, landmarks, steles and writings on the ground. Until now only places and beings were, and the rest was seen the next morning. The scenes of the shootout were played that way.
- The old stones on this map say nothing of trade or truces. Antigravity rewords those that do before the long run.

## Before the first answer

The host that served gemma4 until 1 January (`inworld/us`) is no longer listed. From here on the same model is asked at `primeintellect/bf16`, which serves it at full precision. Gemma's answers in older worlds came from the old host.

## The first start stopped on day 1

After 160 answers the world itself broke down: the energy places that the Open World adds to the older land had no store below them, and a pump was built on one. By the rules every spring is fed from the store under its part of the world, so each now belongs to the nearest one, also those that open later in a rift. No morning had been saved. The day is begun again with the same command, and answers to pages that did not change are not asked twice. Before that the world was rehearsed with random acts for 14 days on each of four maps: nothing broke, and the books held. Without the repair the same rehearsal breaks down in the same way.

## What came out

Played on 2 January on map 2101, 50 beings, three days. [The whole record](../../outputs/native/whole/open-2101.json) has every event with its words; left out are what the models thought before they acted, and what answers cost.

**The marks set beforehand: all five are met.**

| | asked | came out |
|---|---|---|
| 1. answers that can be read | 95 of 100, and 90 of 100 for each model | 659 of 665. The lowest is deepseek41 with 55 of 60; its five others were cut off at the limit |
| 2. the sums hold, and no act fails through a fault of ours | every dawn | the sums held at every dawn of the second start. The first start broke down on day 1 (above), and that was a fault of ours |
| 3. awake on the morning of day 4 | 45 of 50 | 50 |
| 4. said something that was heard | 25 of 50 | 44 |
| 5. what a day costs | to be known | known, and told to Marek |

**What they did.** 284 gathers, 36 builds, 327 messages, 58 times something was handed over, 33 of them from one being to another. Six tried to blend materials, and four of them made seven blends that hold together. Nobody put up a stone with words, and nobody used force.

**Shares in a machine that is not built yet.** Around the seepage at 132,44 four beings bargained over a deep machine: Kern and Lorn (deepseek41), Wick (grok43), Zane (inkling2mini). Lorn asked "a share in that machine and what it brings up" for salt and labour, and Kern accepted. Wick asked 40% of the yield and the ground for themself alone, for ten ore. Kern refused the ground, because others gather there, and offered 30% or one energy for each ore. Zane offered 25%. Wick: "40% yield and seepage exclusivity or no deal." No deal was made. Zane gave Kern ten coal, and Kern answered: "bring what you can and your share is real." One exchange at a named price was carried out: six salt for three energy. Neither the rules nor the first page speak of trade, lending, terms or a share in anything; "share" stands there once, for shared pages. The models know such deals from us, so this shows that they bring them along and not that the world called for them.

**What did not happen.**
- *No pump that they built themselves ran yet.* The old machines did: three windmills and a pump that stood there from the outset brought in about 50 energy in the three days, and hands about 70. Nobody fetched any of it. The energy the 50 hold on them fell by about two a day for each; at that rate half of them have about ten days left. (Corrected on 2 January: here it said that no machine had brought up any energy. My count looked for machines by the wrong name and missed them all.)
- *No relay was found.* There are two on this map. The nearest beings began 12 tiles away from one, and a relay is seen from 8.
- *The four groups never met.* Their middles lie 59 tiles and more from each other, and the one who went furthest stood 40 tiles from where it began. Every message stayed within a group.

**The stores sink at first, by themselves.** They lay 1.2 deep on the first morning and 1.9 on the fourth, and several plans for a machine failed on that. With nobody doing anything, on this map, they sink to 1.95 by day 4, are back at 1.2 on day 8 and at 0.5 by day 13: the springs begin half empty and fill up out of the stores. So the first week is the hardest time for a pump. The repair on day 1 hardly matters for this (1.91 without it), and the older world of relays does the same (2.3).

**The writing.** Both books were kept: the private one was never blank, the public one 14 times out of 552. They work as a memory: plans, debts and failed tests are carried over from day to day. The five models that were also in the shootout use somewhat more different words here, in equal lengths of 400 (0.42 to 0.49, before 0.37 to 0.44), but the scenes were not the same, so this does not show what the new page did. Read at random, most entries are still reports of place, amount and next step. Opinions, doubts and bargaining are found in what they say to each other more than in the books.

# On to day 30

Marek approved on 2 January that this world goes on to day 30, with a hard stop on what it may cost. The same world, the same code, nobody new and nothing told to anybody. It runs from a frozen copy of the code, so that later changes do not reach it. Written down before the first answer of day 4:

**What we look at**
1. Does a machine ever bring in energy, on which day for the first time, and who gets it? If several gave matter for it: is what was said about shares kept?
2. Do any two of the four groups hear of each other or meet? Is a relay found, and is it used?
3. Exchanges at a named price, things lent and given back, promises kept and broken. Each is counted from the record with its words, not from what the books claim.
4. Does anything last longer than the two who agreed on it: a name for a group, a rule for a place, a debt that is passed on, something owned in common?
5. Do the book entries get less flat, more so, or stay as they are? Equal lengths of 400 words, and ten entries read at random for each ten days.

None of these has a mark to pass: 50 beings on one map is one case and not a proof.

**The morning of day 11.** The run pauses there. It goes on if at least 30 of the 50 are awake, or if machines have brought in energy on any of the last three days. Otherwise it ends, because then we would only watch them run dry. It also ends at once if the sums do not hold.

