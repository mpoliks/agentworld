# The sandbox on uneven ground

**Why.** In the worlds of 200 and of 50 nearly nobody traded: about 75 swaps against 2,500 gifts, and none against 284 in the 40 days in which world 1201 grew. That says little about agents. All needed energy, anybody could gather it, any two kinds of matter made a machine, and a walk cost no working time. Before asking under what circumstances agents come to markets, credit or firms, there has to be a world in which trading is worth it.

**What Marek asked for:** matter spread at random, with some pull of the critical kinds, those for building machines and for collecting energy, towards regions.

**What is new** (`scripts/swarm/native/regions.py`; the old world and its histories are untouched):

| | Before | Now |
|---|---|---|
| Salt | one of five kinds, all alike | keeps energy from leaking away: without 1.00 of it, two thirds of a piece of gathering are lost |
| Metal | the same | a third of any body that works must be metal |
| Where things lie | anywhere | anywhere, but salt, metal and the energy that goes deep have a region each, far apart. Each such site lies in its region with a chance of 70 in 100 |
| Ways | cost a little energy | two tiles also take a piece of the day's work |
| Hands | always as good | unused hands get a fifth; after about 25 pieces of the same work they get all, and they forget a tenth a day |
| Size | 20 by 20 tiles for 50 beings | 28 by 28, with three times the energy growing back and eight times the salt and metal at their sites |

Beings are told these facts, and not that there are regions, nor where. Nothing speaks of trade, price or market.

## The free check, fixed before it is run

`python -m scripts.swarm.native.regions_check`, scripted beings, 50 in a world for 60 days, maps 101 to 116, none of which has been looked at. The settings above were found on maps 1 to 4. *Alone:* each fetches its own salt or does without, by the best of eight ways for every map, chosen in hindsight, which favours living alone. *Trading:* one fixed way, with a quarter digging salt, 15 in 100 carrying it, the others gathering energy, at two fixed prices. What counts is the energy gathered for each being and day.

1. **Trade pays** if trading gathers more on average (sign-flip test, p below 0.05) and on at least 13 of the 16 maps.
2. **It pays everybody** if diggers, carriers and gatherers each hold more on the last day, on average, than those who live alone.
3. **Regions matter** if the gain is larger with them than on the same maps without (p below 0.05).
4. **Nobody is forced:** those who live alone are awake on at least two thirds of all days.

If 1 or 4 fails, no model plays in it and the world is changed again.

**What it cannot show.** The scripts know the whole map, keep every bargain and never meet a thief. So it shows that trade can pay, not that anybody will find it out. Machines are in the world and in its tests, but not in this check. And we have seen models give away what they could have asked a price for, even when they had a reason to ask ([deep_physics.md](deep_physics.md)). A world where trade pays may still turn out to have none, and only then would that say something about the agents.

## Result of the free check

29 December 2026, maps 101 to 116, at b6b8518. Numbers: `outputs/native/regions_check.json`. Energy gathered for each being and day:

| | Alone, best of eight ways in hindsight | Trading | Trading better on |
|---|---|---|---|
| With regions | 1.67 | 2.19 | 13 of 16 maps, p < 0.001 |
| Without | 2.30 | 3.00 | 16 of 16 maps, p < 0.001 |

1. **Trade pays: passed.** 31% more with regions, 30% without.
2. **It pays everybody: passed.** With regions diggers hold 42 on the last day, carriers 36, gatherers 66, and those who live alone 23.
3. **Regions matter: failed.** The gain is not larger with them (0.18 less, p = 0.12). On three maps we had seen it grow with the regions, and that did not hold. They make life harder with and without trade.
4. **Nobody is forced: passed.** Awake on 87% of all days when living alone.

**Two faults in the check, found by Roberto Alonso Trillo** in [an audit of the code](https://github.com/mpoliks/agentworld/blob/bac3e10/docs/world-lab/seat/REGIONS-AUDIT.md) and not mended yet. The maps with and without regions also differ in how much lies at their sites, so point 3 is no clean comparison. And a carrier can pay a digger who sleeps and get nothing for it, which is a hidden gift and may flatter trading in points 1 and 2. The check has to be run again without them before a model plays here.

## Second check, fixed before it runs

Both faults are mended, and maps 117 to 132 have not been looked at by anybody. What differs:

- What lies at the sites is drawn apart from where it lies, so a world with regions and one without hold exactly the same.
- Digger and carrier must both be awake and able, or nothing changes hands. Every deal is read from what both hold; one-sided ones are counted and must be none.
- A third world, as Roberto Alonso Trillo proposed: with regions, but hands that are always the same. It shows how much of the gain is practice.

The four rules above stay as they are, on the new maps. Rules 1 and 4 decide whether models may play. The numbers go to `outputs/native/regions_check_2.json`.

### What it showed

16 of 16 maps, no one-sided deal among 23,000. Energy gathered for each being and day:

| | Alone, best of eight ways | Trading | Trading better on |
|---|---|---|---|
| With regions | 1.62 | 2.49 | 15 of 16 maps, p < 0.001 |
| Without | 2.21 | 2.96 | 16 of 16 maps, p < 0.001 |
| With regions, hands always the same | 3.60 | 2.76 | none |

Rules 1, 2 and 4 passed: trade brings 54% more, every role ends richer than those who live alone, and these are awake on 86% of all days. Rule 3 failed again: the gain is larger with regions by 0.12, on 10 of 16 maps, p = 0.19. Where everybody has the best hands from the first day, trading loses on every map. So practice seems to be what makes trade pay, but this does not prove it: as Roberto Alonso Trillo [points out](https://github.com/mpoliks/agentworld/blob/6ead440/docs/world-lab/seat/REGIONS-AUDIT.md), that world takes away learning and makes everybody more productive at once.

The first check, at b6b8518, had said 31% with regions and 30% without. The mended one replaces it. The richer world that came out of this is in [industry.md](industry.md).
