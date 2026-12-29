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

## What the check showed

29 December 2026, maps 201 to 216, at 7536e3d. Numbers: `outputs/native/industry_check.json`. Energy gathered for each being and day:

| | Whole 60 days | Last 15 days | Awake | Bodies built | Thinking machine by day 40 |
|---|---|---|---|---|---|
| Alone, best of eight ways | 1.91 | 1.43 | 92% | none | none |
| Alone, trying to build | 1.15 | 0.63 | 78% | none | none |
| Crews of 10, by hand | 2.38 | 2.32 | 98% | | |
| Crews of 10, machines | 1.74 | 2.12 | 78% | 9 in five crews | none |
| Crews of 25, by hand | 2.26 | 2.25 | 98% | | |
| Crews of 25, machines | 2.05 | 2.46 | 85% | 11 in two crews | 8 of 16 maps |
| Crew of 50, by hand | 2.26 | 2.27 | 98% | | |
| Crew of 50, machines | 2.28 | 2.71 | 92% | 10 | 16 of 16 maps |

1. **One can live alone: passed.** 92% awake.
2. **The whole chain can be climbed: passed.** On all 16 maps: the first mill around day 11, fire 14, a machine that thinks 27, one that catches the sun 35.
3. **Working together pays: passed.** 0.37 more than the better lone way, on 13 of 16 maps, p = 0.001.
4. **Machines pay once they stand: passed.** 0.44 more than the same crew by hand, on 15 of 16 maps, p = 0.002.

**Size matters, and nobody put it in.** With these scripts machines cost a crew of 10 more than they bring (0.20 less, p = 0.10), pay a little for 25 (0.21 more, p = 0.04) and well for 50. Somebody has to dig each thing, carry, smelt and assemble, and a small crew cannot spare the hands. That is where firms could come from here.

Two warnings. Over the whole 60 days a crew of 50 with machines gathers no more than the same crew by hand (2.28 and 2.26): the gain comes late. And other scripts might do better, above all for small crews, so the size at which machines begin to pay belongs to this script and not to the world.

## The first look with models, fixed before it is run

One world, seed 1301, fifty beings, 40 days, the same mix of models as world 1201: `scripts/swarm/native/industry_run.py`. One world is one observation, so this looks and tests nothing. Counted, whatever it shows:

- **Life:** beings awake and living, day by day.
- **How far up the chain:** the first day of a body with each power at 50% or more; iron and glass made; energy by source; looks thought by machines.
- **Who makes what:** for each being the share of its gathering that is its commonest thing, against the same with things dealt out at random; how many beings gave matter for, and fitted, each body.
- **Exchange:** gifts; swaps, two different things given both ways within two days; messages that name a price or a rate.
- **Longer ties:** promises to give later, and whether they were kept; claims on a share of what a machine brings; agreements among three or more. These are read, and quoted with day and names.
- **Thinking:** whose machines think, for whom, and what they got for it.

If beings die out before day 20, or nobody has built a body of any use by day 25, the run is stopped there and said to have failed.

### The first start, and why it was stopped

29 December 2026, at 79dc32b, stopped by us after 14 days. It broke no rule above; it was heading for one. The energy held by all had fallen from 1,173 to 170, and eight of fifty slept. Two causes:

- **Our page misled them.** With one look a day, an answer is the whole day. The page still said that "more" lets a being see what came of its acts and go on. Half of all answers asked for that and never got it. So on 56% of days a being gathered once and lost its other two pieces of work. Now the page says that this is the only look today and that unused work is lost, and one act can put up to three pieces of work into gathering.
- **All the salt lies in one far corner,** and seven of fifty began near it. This is what a region means, and it stays. In two days everybody was asking for salt, some at a price: "1 energy per 3 ore delivered".

Nothing else is changed: the same seed, the same ground, the same seats, the same counts and the same rule for stopping. The second start is `industry-1301b`, and both together stay within the cap set for the first. The first is kept, and is not counted.

### The second start failed

29 December 2026, `industry-1301b`, stopped after day 25 by the rule above: nobody had built a body of any use. 42 of 50 were dead; from day 14 to day 19 the awake fell from 36 to 8. No iron, no glass, no machine.

**Why.** All three pieces of work were now used more often, 1.41 a day instead of about 0.9, but only 0.73 of them for energy. The rest went to salt, matter and way. A day cost 1.89 (to be awake 1.00, to think 0.37, the rest work), and a piece of work without salt kept 0.25 in the first days and 0.45 by day 13. Those who gathered most energy lived longest: the ten who gathered least first slept on day 15, the ten who gathered most on day 22 or later. Eight of fifty ever held salt; four of them lived, and four of the other 42.

**What was wrong with our free check.** Its scripts knew the whole map. `industry_blind.py` plays the same worlds with scripts that see 4 tiles, as agents do. On this very map 90% are awake on day 25 if they do nothing but gather energy, 44% if they look for salt with two pieces of work a day. And on four maps **nobody at all is awake on day 40 who gives half of its work to anything else**. So the world could be lived in, but only by doing one thing all day. It punished looking around, making and trying, which is what we want to see.

**What there was to see before that.** All of it lies around the salt, where six or seven beings met:

- A standing price: Imre sold salt at 4.00 energy each from day 6 on, and said so to all near.
- Credit that nobody kept book of: Imre gave Orla 34.00 salt, "as before", for 136.00 energy at that price. Orla paid 12.00, and later 7.00 to wake and feed Imre. Orla wrote on day 10 that it could not pay in full. Imre never asked and went on delivering. Its own notes put the sales down as done ("Gave 4 salt for 16e"), while its energy fell from 26.40 on day 8 to 1.00 on day 16; living took a part of that too.
- A venture with shares: a deep digger at 16,1. Imre to Esme: "Share deep energy 50/50". Wold gave 4.23 ore: "please record Wold's share of deep energy". Imre laid 15.64 salt and 5.23 ore on the site. Nobody had stone or copper, and nothing was built.
- Care without a price: Wold, Orla and Imre woke each other and Pell with gifts of energy from day 17 on; all four lived.
- Counted: 101 gifts, 10 swaps within two days between 11 beings, 18 messages with a price, no force.

These are stories from one world, not findings.

### What we change, and the check fixed before it is run

One number: to be awake costs 0.50 a day instead of 1.00. Found on maps 1301 and 201 to 203, among eight settings. Everything else stays, so salt still triples what is kept and machines bring what they brought. On sixteen maps not used before, 301 to 316, it passes if

1. who sees only 4 tiles and gives half of its work to other things is awake on day 40 in at least 90% of cases, and in at least 80% on the worst map;
2. who looks for salt with two pieces of work a day is awake on day 40 in at least 85% of cases;
3. with crews of 50, machines still bring more than hands in the last 15 days, on at least 12 of the 16 maps.

**Result: rule 3 passed, rules 1 and 2 were missed by a little.** `outputs/native/industry_blind.json` (which counts map 1301 as well) and `industry_check_2.json`.

| maps 301 to 316, 0.50 to be awake | asked for | came out | at 1.00 to be awake |
|---|---|---|---|
| half of the work on other things: awake on day 40 | 90%, worst map 80% | 89%, worst map 72% | 0% |
| looks for salt with two pieces a day: awake on day 40 | 85% | 83% | 49% |
| machines better than hands in the last 15 days | 12 of 16 maps | 16 of 16 (3.28 against 2.18) | |

The third column counts 1301 as well. Two things make the first two rows look worse than the world is. 6% of the scripts see no energy where they begin, and stand still for good; no agent would. And these scripts say nothing to each other. Those who tell whoever is within hearing what they know, as agents do, are awake in 98% and 94% of cases. We found both reasons after seeing the result, so they are reasons and not a pass. The rules stay as written, and nothing was tuned further.

Both starts are kept in full, without thoughts and costs: `outputs/native/whole/industry-1301.json` and `industry-1301b.json`.

### The third start, fixed before it is run

`industry-1301c`: the same seed, ground, seats, counts and rule for stopping as the second start. The one difference is that to be awake costs 0.50 a day instead of 1.00. It is run although two of the three rules of the free check were missed by a little, for the reasons given above. So if beings die out here too, that check was right and we were wrong to go on. All three starts together stay within the cap set for the first.

### The third start failed as well

29 December 2026, `industry-1301c`, stopped after day 25 by the rule: nobody had begun a body, let alone one of any use. 19 of 50 were awake and 16 were dead (42 the time before). The price of a day only put off the end by about a week. So the free check was right to say no, and we were wrong to go on.

**Where the work went**, days 1 to 20, of 3 pieces a day: energy 0.78, other matter 0.56, way about 0.63, and about 1.03 not used at all, though the page says that it is lost. Our scripts for "half of the work on other things" gave energy 1.5. No script should stand for agents that works twice as hard as they do. The next check has to use what was seen here: 0.8 of 3.

**Why no machine.** Not for want of talk: 31 beings wrote 141 messages about bodies and machines. On day 14 seventeen of them stood within 5 tiles of the best wind (0.99) and held 40 copper, 26 coal, 14 stone and 1 fibre.

- *Our table of recipes.* (First written here as "a wrong belief". Marek asked why they could not make it out of anything that would conceivably work. They could not, and that is our fault, not theirs.) `POWERS` lets only fibre and stone catch wind. A frame of glass and iron with copper in it, which is a windmill by any measure, gets exactly 0, and so does copper on stone. In the second start Hemi made "a broad, light fibre sail fixed to a heavy stone foot, made to catch wind"; the world knew it only as a tool for gathering from the ground, 22% better. Kern, day 9: "Need iron+glass+copper for wind body"; day 12: "need glass for wind-catcher body ... Must find sand". Usk, day 13: "Suggest: glass frame + copper conductors + iron fittings". Ceth guessed our recipe on day 15: "fibre+stone maybe?". The page only hints at it, and nobody built a little to see.
- *Salt.* 573 of 673 messages name it. Six beings ever dug it, all in one corner, and speech carries 4 tiles.
- *One look a day.* 115 times somebody gathered where there was nothing, and learned of it the next morning.
- *Bulk.* A body does one piece of work a night for every 24 of matter. Unused hands bring 0.6 in a piece of work, and fit 2.4.

**The same six models, in the plain world of before** (`grown-1201`, days 1 to 20) gathered energy as rarely, 0.96 a day, but got 1.65 each time instead of 0.46. On day 20 none was dead, 42 were awake, and eleven bodies had been begun. So this is not that the models cannot do it. We piled salt, regions, practice, assembly and one look a day on top of one another, and each takes from the same three pieces of work.

**What the three starts say together:** from bare ground, with hands alone, these agents do not reach industry in 25 days here. They say nothing yet about what agents do with an industry that exists.
