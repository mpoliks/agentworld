# The ground hangs together: a world in which standing still costs something

Begun on 30 December 2026, before anything was built. No model has lived there yet. Marek chose the direction in one word: rivalry.

## Why

In [Written 1401](anything.md) a being that plays well can live alone, and once it holds enough it has nothing to want more for. Roberto Alonso Trillo worked this out from the rules ([REASONS.md](https://github.com/mpoliks/agentworld/blob/ws/H6-world-lab/docs/world-lab/seat/REASONS.md)):

- When every need is covered, more energy is worth nothing for staying awake. So there is no reason to lend or to invest, and no rate of interest follows.
- Working together helps with rescue and with some production, but a gift or a plain swap brings much of that too.
- A machine of twice the matter does twice the work. Eight who put their matter together get no more than eight who do not.

An absence of firms, credit and shares in such a world says little about agents.

## The change

One change in the physics, and nobody is told what it is for.

1. **The deep energy of a region is one store.** Today each deep place is its own. Now what is brought up in one place sinks the level under all places of the region. It fills again slowly.
2. **The places on the surface are springs of that store.** They grow back as long as the level is high, and less as it sinks. Until now they faded by the calendar, whatever anybody did.
3. **A machine reaches as deep as its body allows.** When the level falls below its reach it brings up nothing, however much is left. So below a certain size a well is worth nothing, and what one being can carry together is soon too little.
4. **A better machine loses less on the way up.** Two wells of the same reach can take the same from the ground and give very different amounts. Otherwise rivalry would only move energy about and burn some of it.

Hunger, writing, talk, matter and force stay as they are. The rules say these things as facts about the ground, and say nothing of competing, owning, lending or sharing.

**Three things had to change besides,** which we found while building it, on maps 801 to 812 that are not used for the check:

- **Sun and wind were a way round everything.** As the world was, the sun alone could have given 13,720 energy a day, and 50 beings need about 110. About 24 units of matter in a machine for the sun fed one being for good, so whoever thought it through needed nobody. Now a piece of work brings at most 1.00 from the sun and 2.00 from the wind, where it was 5.00 and 7.00. Both are a poor living that nobody can take away.
- **Digging only moved energy about.** At first a store filled up by the same amount every day, and what the wells brought the springs lost. Now a store fills the faster the more is missing in it, as groundwater does. So digging can bring more for all, up to a point.
- **A well took so much salt** that bringing it used up what the well gave. A piece of lifting now takes 0.30 salt, where it was 1.00.

**What could come of it, none of it promised:** wells that several build, advances to be there before others, parts in what a well brings, work for those whose spring is dry, limits that a region agrees on and breaks, and fights.

**What could go wrong:** everybody burns more for the same energy and nobody is better off. The poor sink faster. A region drains itself. Each of these would be a finding, but a world in which it always happens teaches nothing.

## The books, put right

An entry used to be written in the same answer as the acts, before it was known whether they worked. In the new world the entry comes first in the answer, before the acts, and is about what is over: the page tells what came of the last acts, and what a being is about to do it can write down only the next time. This takes no extra calls.

## The free check, and its rules

Scripted beings only, 50 on each of 16 maps that nobody has looked at (901 to 916 at first, then 917 to 932, then 933 to 948, then 949 to 964), 100 days. All five must hold, or no model is asked to live there. Rules 1 to 4 were published before anything was built. Rule 5 and the words in brackets were added while building, before any of the 16 maps was run.

1. **Standing still costs.** Beings that only gather at the surface get at least a quarter less energy in days 61 to 100 when others dig (24 of the 50) than when nobody does.
2. **Together beats alone at the same expense.** Crews of eight that sink one well get more energy per being in days 61 to 100 than eight who put the same work into wells of their own, on at least 12 of 16 maps. [Both kinds live on the same map. The same expense is the same number of pieces of work a day.]
3. **An advance can pay for both.** A crew that is short of matter and gets it on credit, and the being that gives it, are both better off after the debt is paid with a fifth on top, on at least 12 of 16 maps. [The lender has 60 units saved. It is compared with the better of two other uses: a well of its own, or a machine for the sun. Matter is priced by the work it takes: unused hands dig 0.6 of it while they gather 1 of energy. One crew of five gets the advance. When all five do, on the practice maps nobody gains, because all of them only race one another.]
4. **It is not the end of everybody.** When all dig as fast as they can, at least half are awake on day 100 on average, and at least a quarter on the worst map.
5. **The sun is no way round it.** Crews of eight with one well get more energy per being in days 61 to 100 than eight with a machine for the sun each, on at least 12 of 16 maps.

The scripts know the ground within 8 tiles of where they begin, and every machine is good by 0.7. They are `scripts/swarm/native/shared_check.py`.

### The first run failed, and what was changed

The first run, on maps 901 to 916, passed three rules of five (`outputs/native/shared_check_first.json`):

| Rule | Needed | Came out |
|---|---|---|
| 1 Standing still costs | a quarter less | **19% less: failed** |
| 2 Together beats alone | 12 of 16 maps | 16 of 16, 4.28 against 1.36 energy a day |
| 3 An advance pays for both | 12 of 16 maps | **11 of 16: failed** |
| 4 Not the end of everybody | half awake, a quarter on the worst map | 90%, 66% |
| 5 The sun is no way round it | 12 of 16 maps | 16 of 16 |

The rules stay as they are. Changed before the second run, on practice maps 801 to 824:

- **Two stores under 50 beings, where it was three.** With three, many who lived at the surface had nobody digging near them.
- **A crew pays its debt with at most half of what is in the well at a time.** Before, it could take nothing for itself until all was paid. That was a slip in the script: its members went back to gathering by hand and the well stopped growing.
- **All five crews of a map are measured,** each in a world in which it alone gets the advance. It was three of them.

The second run is on maps 917 to 932, once. **If it fails as well, no models play,** and the world is thought through again with Roberto.

### The second run passed, and does not count

On maps 917 to 932 all five rules held. Then a rehearsal of the real loop with made-up answers showed a hole in the engine: a machine of 3 stone brought up almost nothing but took as much out of the store as a large one, so anybody could have emptied a region at no cost. Now reach, what is lifted, what leaves the store and the salt all follow the true size of a machine. Because this changes the world, the check is run again, on maps 933 to 948, once, with the rules as they are.

### The third run: all five rules held, one of them wrongly

Maps 933 to 948, run once, with the engine as the models will find it (`outputs/native/shared_check.json`). Energy is per being and day.

| Rule | Needed | Came out |
|---|---|---|
| 1 Standing still costs | a quarter less | 1.01 against 2.21 when nobody digs: 54% less |
| 2 Together beats alone | 12 of 16 maps | 16 of 16, 3.94 against 1.03 |
| 3 An advance pays for both | 12 of 16 maps | 13 of 16; the crew gains 0.76, the lender 0.34 |
| 4 Not the end of everybody | half awake, a quarter on the worst map | 77%, 48% |
| 5 The sun is no way round it | 12 of 16 maps | 16 of 16, 4.29 against 1.32 |

Three things that we did not look for:

- **Credit is worth most to those who would lose the race.** On the practice maps most crews gained little from an advance. Those who got least without it gained most, because it brought them to the store before it sank out of reach.
- **How a debt is paid matters as much as whether it is given.** When the well had to pay everything first, the borrowers often lost. When it paid with at most half of what was in it, they nearly always gained.
- **Digging makes the diggers richer and costs lives.** When nobody digs 97% are awake on day 100, when all do 77%. This world is harsher than the last one.

### Roberto found a fault: rule 3 had not passed

In [GROUND-CHECK.md](https://github.com/mpoliks/agentworld/blob/ws/H6-world-lab/docs/world-lab/seat/GROUND-CHECK.md) Roberto Alonso Trillo read the script and found that the lender's other choices were cut short. The one who wanted a machine for the sun gave up before it was built, and the one with a well stopped after the first load. So lending was held against too little, and **the pass of rule 3 in the third run does not count.** What is changed, set on the practice maps 801 to 816:

- All three uses of the savings go on until the 60 units are in place. A debt is paid to the last cent, and only what really came counts as paid.
- With that, lending with a fifth on top brings the lender a little less than its own machine for the sun does, while the crew gains much. **Rule 3 fails there as it was written, and it stays in the check as it was written.**
- The fifth was our guess. What matters for the world is whether there is any price at which both gain, for the beings will settle the price themselves. So there is a **rule 3b:** at 4 energy for a unit of matter, fixed before the run, both are better off on at least 12 of 16 maps. On the practice maps this was so on 13. Looked at pair by pair both gain in only about half the cases, so whom one lends to matters.
- **Rule 6** is new and answers the doubt in [GROUND.md](https://github.com/mpoliks/agentworld/blob/ws/H6-world-lab/docs/world-lab/seat/GROUND.md) that rivalry may only be forced on them: one crew that digs when nobody else does gets more than if it stayed at the surface, and one crew that stays at the surface when all others dig gets less than if it dug, each on at least 12 of 16 maps, days 61 to 100.
- Rule 1 now compares the same beings in both worlds, and all rules are judged on unrounded numbers.

If rule 3b or any rule but the old 3 fails, no models play. The fourth run is on maps 949 to 964, once.

### The fourth run: every rule but the old third holds

Maps 949 to 964, run once (`outputs/native/shared_check.json`). Energy is per being and day; days 61 to 100 except for credit, which is over all 100.

| Rule | Needed | Came out |
|---|---|---|
| 1 Standing still costs | a quarter less | holds: 1.17 against 2.17, the same beings |
| 2 Together beats alone | 12 of 16 maps | holds: 15 of 16, 4.09 against 1.14 |
| 3 An advance with a fifth on top | 12 of 16 maps | **fails: 7 of 16.** The crew gains 0.51, the lender loses 0.02 |
| 3b An advance at 4 energy for one of matter | 12 of 16 maps | holds, only just: 12 of 16. The crew gains 0.35, the lender 0.93 |
| 4 Not the end of everybody | half awake, a quarter on the worst map | holds: 87%, 66% |
| 5 The sun is no way round it | 12 of 16 maps | holds: 16 of 16, 4.38 against 1.35 |
| 6 They would dig of their own accord | 12 of 16 maps, twice | holds: the first crew gains 2.00, the last 2.53, both on 16 of 16 |

So the ground gives a reason to dig, and to dig together. Credit is worth it at some prices and with some partners: at the dearer price both sides gain in 44 of 80 pairs, and in 73 the debt is paid in full. When all five crews borrow, each gains 0.28 where one alone gains 0.51.

**Not settled:** 3b holds with no room to spare. All energy that a well brings up is counted for its owners even while it still lies in the store. And one owner who buys matter and labour might do as well as a crew, which is the comparison that Roberto is writing.

**What the check cannot show:** that an organisation is needed. For that, a crew has to be held against the best that swaps, rent, gifts and plain debt can do. Roberto's note sets out how.

## The runs

If the check passes: worlds of 100 days with 50 beings each, all played by models, on the maps 1501 to 1503. The same three maps without the change are the comparison: there every deep place has a store of its own and the springs flow whatever anybody lifts, and all else is the same, poor sun and wind and the new books included (`Apart` in `shared.py`). The main measure is Roberto's, fixed in [GROUND.md](https://github.com/mpoliks/agentworld/blob/ws/H6-world-lab/docs/world-lab/seat/GROUND.md) before any model has played: how many wells go on producing, and still give energy to at least two of those who built them, after another of the builders has died. One world is one observation, so three can show what is possible and not how often it happens.

**Since 30 December with `--live`:** time then passes within the day, so that a deal need not take several. See [real_time.md](real_time.md).

`scripts/in_docker.sh python -m scripts.swarm.native.anything_run --ground shared --live --seed 1501 --days 100 --cap ... --spend-approved`, and the same with `--ground apart` for the comparison.
