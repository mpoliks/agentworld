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

## What came out by day 30

Played to the end of day 30 on 2 January. [The whole record](../../outputs/native/whole/open-2101.json) now holds all thirty days. The sums held at every dawn. 4,465 of 4,574 answers could be read; most of the others are deepseek41's, which were cut off at the limit (84 of 424) and asked again. On the morning of day 11, 49 were awake and machines had brought in 108 energy in three days, so it went on.

**Of the 50 who began, 31 died and 19 are left.** All but three of these deaths fell on day 19 or later. It was written above that nobody new comes in; that was wrong. The world itself sends newcomers when somebody has died, 29 in all, each with about 22 energy. The 46 living at the end hold 437 energy, but 319 of it is held by newcomers. Without them this is a world that runs dry, and every number below that does not say otherwise is about the 50.

| energy over the thirty days | |
|---|---|
| held by the 50 at the start | 1,444 |
| dug by hand | 611 |
| brought up by machines that they built themselves | 293, and nearly all of it was fetched |
| brought up by the four old machines | 448, and **none of it was fetched** |
| brought in by newcomers | 655 |

A being uses about 2.3 for each day it is awake: 0.7 to think, 0.5 to be awake, and the rest to move, to gather and in leaks. Its hands bring in 0.4 to 0.6. (Corrected on 2 January after the run on [map 2102](open_world_2102.md). This said "roughly 1.2", which counted only being awake and thinking.) So nobody can live by hand alone unless they hardly think. Zeld shows the other way: 2.4 answers a day, "pure conservation", and their energy grew from 7.7 to 17.7 in nine days.

### The five questions

**1. Machines, and who gets what they bring.** The first pump that they built themselves ran on day 4. Two large ones had many hands in them, and each paid out to one being.

| | Isko's pump (program 15) | Brim's pump (program 19) |
|---|---|---|
| others who gave matter or energy for it | 8 | 6 |
| brought up | 117 | 127 |
| paid out to the one who gave it its orders | 118 | 92 |
| paid out to anybody else | 1.0, in two takes of 0.5 by beings with almost nothing | 1.6 |
| given away by that one, in all | 9.4 | 26.0 |
| of those who had helped, alive at the end | 1 of 8 | 4 of 6 |

Isko held 54 to 80 energy from the morning of day 11 to the end. On day 9 Isko had told Anso "you'll get a fair share within hours, not days". Anso never got it, and died on day 23 beside the pump. Nobody took the pump over and nobody changed the orders that Isko gave it, though it was never locked. Brim stopped their own pump from day 10 to 18 to spare its salt, then started it again and gave 19 energy to three others in a day, "no promise required". A third pump, Toll's (program 24), was called "open to all" and was treated so: Toll took 22 energy from it and gave 17 to others, mostly to wake them.

The two places differ in what lies there, so this does not prove that the difference between two owners decided who lived.

**2. Meeting, and the relays.** The four groups never met as groups, and the people of Isko's pump never exchanged a word with any other group. A few who wandered did meet others, above all on the Alkali Flats; they talked, and twice they traded. Relay 1 was found on day 9 by Noor, and later both relays by newcomers. Nobody ever brought what a relay asked for.

**3. Exchanges, loans, promises.** 310 times a being handed something to another. In 14 cases both sides delivered and their words name a price, a promise or a loan.

*A price for energy came up around 128,39 and moved with need.* Kern dug sulfur there, and it was offered for energy, in front of everybody:

| day | sulfur for one energy |
|---|---|
| 13 | 0.5, then 0.6 |
| 16 | 1.2, "the rate stands for anyone" |
| 18 | 2.0, then 3.0 |
| 19 | 3.0, and coal for the first load |
| 24 to 30 | 2.0 |

Accounts were kept and settled in words. Lorn: "Is the 0.60 sulfur mine to Toll or to you? Tell me plainly so I pay the right party once." Kern would not take over somebody else's debt: "Lorn's debt to you is his own."

*Loans of energy began on day 11.* Before that only salt had been lent. The word "repay" is in 38 messages of days 11 to 20 and in none before. Zinc lent Eir 1.5 energy, and Eir paid with their last 0.9 obsidian: "I keep my word even at zero." Almost everything that was promised between two was done. What was not kept, and could not be held to, is the promise of a share in what a machine will bring.

**4. Does anything outlast the two who agreed on it?** Two things, and both are odd.
- *A debt to a machine.* Sabe's furnace (program 11) lay open with energy in it, and several took from it as a loan and wrote it down. Sabe paid back 4.2. Quin owed it 2.0, and paid 0.5 on day 24 and 0.5 on day 28, after Sabe had died, to a machine that nobody owned any more.
- *Ownership after death.* Cobb's old pump stood at 57,10. Its lock fell when Cobb died on day 21. From then on the page of Zeld and of Goss, who stayed three and two tiles away from it, said: "open to anybody, in its store: 101.21 energy". Zeld went on to write "Cobb's pump" and how much it held. Neither ever tried to take any, in ten days. At the end it held 120, and Imre and Hale, of the same group, had died on day 29 for want of half a unit.

No group took a name, no place got a rule, and nothing was owned in common by agreement. Nobody used force.

**5. The writing.** It stayed as it was. In equal lengths of 400 words the private book has 0.39, 0.40 and 0.41 different words in the three parts of ten days, the public one 0.39 each time. Read at random, ten for each part, most entries are still place, amount and next step. None of 4,038 private entries was blank, and 64 public ones.

### What was our doing

- **The old machines belong to beings who began 46 to 85 tiles away from them.** In the older worlds an owner begins beside what they own. The Open World moves everybody to the settlements afterwards and leaves the machines where they were, with their locks. So 448 energy, more than all pumps that they built, was brought up for nobody. This is a fault of the set-up and not a finding about absent owners.
- **The newcomers hide the decline.** The newest code sends them on fixed days whatever happens, which is better for a comparison, but they have to be counted apart.
- **The page spoke against itself about the deep energy** during the whole run (mended since, but not in this world). One pump at 16,115 was built in vain because of it.

### What it says about the question

It is one world, and a poor one. What can be carried over as a question for the next: between two beings who can see each other, a deal cost next to nothing here and was nearly always kept. What they did not find is a way to hold a *share* in something that goes on producing: no order that pays several, no vote, nobody who steps in. They left it to the goodwill of one. The means were there, since a machine can be ordered to give to more than one. Whether they find it in a richer world, or with the written agreements that machines can now read, is what the next run can show.
