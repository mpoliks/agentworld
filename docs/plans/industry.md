# A longer way from the ground to energy

29 December 2026. Asked for by Marek: more than three materials, several kinds of machines, a more complex way to make energy, and compute as a physical thing that needs raw materials and upkeep.

## Why

In world 1201 nobody traded, because everybody needed the same one thing and could pick it up alone. [Uneven ground](regions.md) gave a reason to specialise. This world gives a reason to *build together*: what lies near the ground is dear to move and to make, and each step up depends on the ones below. Nothing in the rules names firms, jobs, trade, prices or credit. A test looks for those words.

## What is in it

| Step | What | Who can |
|---|---|---|
| Dig | stone, clay, fibre, ore, coal, sand, copper, salt. The last five lie mostly in regions of their own | hands, better with practice; any machine, badly |
| Smelt | ore to iron, sand to glass, with a third as much coal | a body that holds a fire |
| Assemble | matter is fitted into bodies, piece by piece | hands, up to five times better with practice; a body made for building |
| Gather energy | from the ground (hands), deep down, wind, sun, coal | each needs its own kind of body |
| Pass on | energy, over up to 12 tiles, with a loss | a body that conducts |
| Think | every look at the world beyond the first each day | a body of copper, glass and iron, with energy |

There is no list of machines. A body has **powers**, and each power follows from the shares of matter in the body (`POWERS` in `industry.py`). The beings are told in words what each power takes ("something broad and light on a heavy foot catches wind"), and they see the numbers on whatever they build. A body good at one thing is seldom good at another.

**Compute is a thing.** A being's own head gives it one look at the world a day. Up to three more are pieces of work of a thinking machine: each takes 0.30 energy and wears the machine. A look is a real call to the model. So more thinking has to be dug, smelted, built, fed and mended by somebody.

**Everything rusts**, by 0.5% a day, and wears with work. So the need for matter never ends, and somebody has to keep things up.

## The free check, fixed before it runs

Scripted beings, no models: `scripts/swarm/native/industry_check.py`, 16 new maps (201 to 216), 60 days, fifty beings alone or in crews of 10, 25 and 50. The script was made on maps 1 to 8. The lone ones live by the best of eight ways for each map, chosen in hindsight. "By hand" is the same crew without machines.

1. **One can live alone.** The best lone way is awake on at least 80% of all days.
2. **The whole chain can be climbed.** Crews of 50 have a machine that thinks by day 40 on at least 12 of the 16 maps.
3. **Working together pays.** Crews of 50 with machines gather more energy than the better of the lone ways (p < 0.05, signs turned at random by map).
4. **Machines pay once they stand.** In the last 15 days, crews of 50 with machines gather more than the same crews by hand (p < 0.05).

If all four hold, models may play. If one fails, the world is changed and checked again on maps not yet used. Reported whatever they show: the same for crews of 10 and 25, and whether one alone ever builds anything.

What this cannot show: whether agents who are told none of this find it out. The scripts know the map, are honest and never quarrel.
