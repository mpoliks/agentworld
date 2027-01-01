# A world that moves: machines that walk and work by the hour

Status: the plan was written on 1 January 2027, before any code. The numbers and the rules below were fixed on practice maps, before the sixteen maps of the check were played. No model plays it before the
free check has passed.

## Why

Map 1600 was still. Fifty agents, 30 days, counted from the history:

| | |
|---|---|
| acts by one agent in a day | 5.7, of which 1.9 are talk |
| days on which all three pieces of work were used | 73% |
| mornings on which an agent stood where it had stood the morning before | 67% |
| way in a day | 1.2 tiles |
| all acts in the whole world in a day | about 267 |
| machines that ever walked | 0 |

The cause is in the rules and not in the agents. A day holds three pieces of work, digging uses them up, and a machine does one thing a night where it stands. A machine could walk only
with a program in Python, once a night. Nobody did that. So one mind moved one pair of hands, three times a day.

What we want to study needs more than that. Whether firms, prices or credit come about, and whether agents dissolve them again, cannot show where nobody has anything to organise. One
mind has to be able to direct much more work than its own hands do, and somebody has to get things from where they are to where they are needed.

## What changes

1. **The hour is the unit, for everybody.** A body does one thing an hour: a being's own body and every machine's. There are 24 in a day. What hands and machines bring in a day stays
   about what it was; it comes in 24 small parts instead of one or three.
2. **Machines can walk.** "Go" is one more thing that a machine can be good at. As with everything else, the engineer judges from what it is and what it is made of. What weighs more
   goes slower and takes more energy for a tile.
3. **Orders.** A being can give a machine, or several at once, a short list of steps in plain words: go to a place or to somebody, work, take, give, build, wait until something is there.
   The machine goes through the list again and again, hour by hour, until it is told otherwise. A being's own body can have orders too, and goes on with them while its mind rests.
4. **Machines hear from afar** whoever built them or last set their word. So nobody has to walk from one to the next each day.
5. **Machines can build machines,** if they are made for it and hold the matter.
6. **Any size works.** What a machine gets done is in proportion to its matter. Ten small ones do as much as one that is ten times as big, in ten places.

## What stays

The ground, the stores that all share, the wells, rust, the locks, force, the books, the writings, free words, the clock by which beings answer one another, and that hands get little
energy out of the ground. All older worlds stay as they are and replay as before.

## What we do not say, and do not count

- The rules say what bodies and machines can do. They do not say what a fleet is good for, and name no job, wage, price, firm, debt or deal.
- No amount anywhere depends on how many beings take part. One being with ten machines gets what ten beings with one machine each get.
- "giver" in the orders is whoever last put something into a machine. That makes a machine possible that hands something out for something else. The rules do not mention such a use.

## The numbers, as found on the practice maps

| | |
|---|---|
| hands | 0.37 matter in an hour at a full place, if practised; 0.11 energy |
| a machine | in proportion to its matter: for each 24.00 of it, 9.00 of matter a day at a full place if it could not be better; the engineer usually says 0.5 to 0.7 of that |
| way | a being goes 1 tile an hour, a machine up to 3; the heavier the load, the slower |
| springs | dry when the store lies 8 deep (it was 4) |
| inflow into the stores | 90,000 hundredths a day for 50 beings if they were empty (it was 45,000) |

Three things were changed on the way, and why:

- **Springs and inflow.** With the old numbers, scripted fleets drew the stores down to 4 deep within 60 days. There every spring ran dry, and who had no machine over the deep died.
- **Hands get half of the energy they got.** With richer springs and hands that work all day, somebody living by hand laid by 154 energy in 100 days, and 42 in the last world. The last change to the
  rules had been made so that this should not pay so well. Now it is 55.
- **The scripted owners got some sense.** The first ones dug matter that nobody used and did not serve their wells, and came out poorer than hands. That was the script. Models get no such advice.

## The free check

Scripted beings, no model, no cost. 100 days on each map, with `python -m scripts.swarm.native.crews_check`.

**It was played twice.** The first time, on maps 5001 to 5016, rule 1 failed: living by hand, 87.7% were awake on day 100, and the rule asks for 90%. The other five held. That result is kept in
`outputs/native/crews_check_first.json`. Practice had been on four maps (801 to 804) with 92% awake, which was too few to know; on sixteen practice maps it was 90%. Nearly all who fell asleep shared a few
half-empty springs with others. So the inflow was raised from 60,000 to 90,000, which gives 94% on the sixteen practice maps (801 to 816), and nothing else was changed, no rule either. The second time it is
played on sixteen maps that nobody has seen, 5101 to 5116.

- **hand**: gathers energy at the best spring it knows, all day. Everybody does.
- **still**: six owners on each map build up to eight machines that dig where they stand, and go round to collect. All others live by hand.
- **crew**: the same six owners, but their machines also walk, and they build one over the deep, which two others serve with salt.
- **crews everywhere**: everybody who can is such an owner.

The rules. All have to hold:

1. **By hand it is still a living.** On day 100, 90% are awake on average, and 75% on the worst map.
2. **Machines with orders pay.** The six owners have laid by more with a crew than the same beings by hand, on 12 of 16 maps, on day 30 and on day 100.
3. **Walking pays.** They have laid by more with a crew than with machines that stay where they are, on 12 of 16 maps, on day 100. In the first version of this rule the day was 30. On the practice maps the
   two are about even by then, and the crew is ahead later.
4. **It moves.** With crews everywhere, bodies do at least 20 times as many things in a day as there were acts on map 1600 (267), on every map, on average from day 21 on.
5. **It holds.** With crews everywhere, 80% are awake on day 100 on average, no world's stores are less than 30% full, and the one in the middle has at least 80% of what it would have by hand.
6. **It can be played.** No day takes the computer more than 3 seconds.

**What came out**, on maps 5101 to 5116 (`outputs/native/crews_check.json`): all six hold.

| | by hand | machines that stay | a crew |
|---|---|---|---|
| laid by after 30 days, the same six owners | 13 | 80 | 78 |
| after 100 days | 44 | 390 | 612 |

With crews everywhere, 94% are awake on day 100 (by hand 96%), the one in the middle has laid by 214 (by hand 57), there are about 320 machines from day 30 on, and bodies do about 7,900 things in a day, at
least 6,978 on every map, against 267 on map 1600. The stores are 72% full. A day takes the computer less than a second.

What it does not show: whether models will give orders at all; and whether the number of machines levels off by itself, since a scripted owner stops at nine.

## The first days with models

Marek said yes on 1 January 2027. Three days on map 1650 with 50 beings, the usual mix of models, and a hard stop on what it may cost:
`python -m scripts.swarm.native.anything_run --ground shared --live --words free --hands bare --crews --seed 1650 --days 3`.

It is a rehearsal and no result: three days on one map say nothing about economies. What it is to show, written down before it starts:

1. Are orders understood? Counted: orders that were taken and orders that were refused, and for what. If more than a third are refused, the form is at fault and is mended before anything longer is played.
2. Do machines with orders do something? Counted on day 3: how many machines have orders, how many of these dug, carried or built anything, how many report trouble, and what trouble.
3. How much moves? Things that bodies did in a day, next to 267 on map 1600 and about 7,900 with scripted owners.
4. Can the models read the page and answer in time? Answers that could not be read, or were cut off.
5. Do beings use their own body by the hour, or do they run out of day?

Maps 1701 to 1703, which were planned with the older rules, go on waiting.

### What the three days showed

Played on 1 January 2027, to the end and within the limit. The plain history is `outputs/native/whole/crews-bare-free-live-shared-1650.json`.

1. **Orders are understood.** 72 were taken, those included that take orders back, and 1 was refused. Of all acts, 81 were refused, most of them for two habits of the models: "take" from the "ground" for digging (25 times), and "move" with the place in the wrong field (11 times).
2. **Few machines do anything.** Of 12 machines on day 3, 6 were there from the start. Three had orders. Three gathered energy from the wind, one dug copper, two passed energy on to their owners, and three work by standing there (two shelters and the common machine below). Four could do nothing, and were told only that there was "nothing for it to work on here": the furnace had no coal, one pump reached 1.9 deep where the energy lay 2.0 deep, one stood on copper, and one at a spring from which the store below cannot be reached. Of that last one the page had told the depth, and that it cannot be reached only by not saying that it can. Two beings worked for two days on a pump for that place.
3. **More moves than before, and less than could.** About 835, 989 and 880 things a day, next to 267 on map 1600. Scripted owners come to 2,547 on day 3 and have 67 machines by then, where the models have 12. The 7,900 in the question were counted from day 21 on, so they are no measure for day 3.
4. **The models read the page and answer.** All 705 answers were read. 27 first tries, all of one model (`deepseek41`), were cut off at the limit and asked again.
5. **Bodies work about 15 of 24 hours.** They run out of answers rather than of day: the last answer comes at hour 14 to 19 for the one in the middle, and only some leave an order for the hours after it.

Not asked, but seen:

- **Prices, and deals carried out by order.** Seven pairs paid energy for matter within three days, and others swapped matter. One being (Wisp) offered 0.5 energy a unit for clay and 2.5 for salt; another (Toll) bought salt at 1 and set out to bring it for 2.5. On day 3 Wisp ordered its own body to "wait until given 3 salt; give 10 energy to Toll; go to 5 14; wait until given 5 fibre; give 7.5 energy to Jost". That a body can wait until it is given something is part of the language of orders and was told to them. What they used it for was not.
- **A common work.** Eleven beings at one clay pit agreed to build a machine that makes the ground grow back faster, for all who dig there, and brought matter for it. It stayed unfinished, and the fault is ours: seven gave 30.5 units of matter to its store, and nobody was told that a machine grows only by what is built into it. It stood at 19.4 of the 24 it needed, with more than enough lying inside.
- **Energy falls.** Beings held 25 each at the start and 20 after three days. Of 318 energy used, 157 went into thinking, 75 into staying awake, 49 into gathering and 34 into walking. They dig matter for machines and live on what they had. The free check took 0.75 a day for thinking; the models use about 1.05. At this pace the first ones fall asleep in the second week, unless their machines pay by then.

Mended after this, before anything longer: a machine without work says what it lacks, with the depth and its reach; a spring from which the store cannot be reached is said to be one; a place written into the wrong field of "move" is understood; "take" from the ground says that the word is "gather"; who gives matter to a machine is told that it lies in the store and that the machine grows by "build", and the page says so too. None of this changes what anything costs or yields.


## On to day 30

Marek said yes on 1 January 2027. The same world goes on from the morning of day 4, with the four mended answers and no other change: `--seed 1650 --days 30`, in stretches of ten days, with a hard stop on what it may cost. If fewer than 15 of the 50 are awake when a stretch ends, it is not carried on.

It is still one map, on which the answers of the world changed after day 3. It can show what comes about and where the world is broken. It cannot show how often anything comes about. Written down before it goes on:

1. **Do machines pay before the reserves are gone?** Awake beings, energy held by beings, and energy brought in by hands and by machines, for days 1 to 3, 10, 20 and 30. The free check had 94% awake and about 320 machines in the end, all of them by scripted owners. If more than a third sleep on day 30, the start is too poor for models, and that is mended before three more maps are played.
2. **Does it move more as it goes on?** Things done a day by hand, by order and by machines, and machines that did something, next to scripted owners on the same map (229 machines and 6,651 things on day 12).
3. **Did the four mended answers help?** Acts refused a day (27 until now). Matter that lies unused in the store of a machine that does not use it. Is the common machine at 5,14 finished, and by whom?
4. **Trade.** Pairs that paid energy for matter, deals handed over by order, what was asked and paid for salt, clay and fibre over time, and who buys in order to sell again. A price counts only when energy and matter both changed hands.
5. **Does anybody work for somebody else?** Beings that were paid more than once by the same one for matter or for work, whose machines bring energy to whom, and how much of all matter in machines the five largest owners have. Counted with the scorecard as it stands (revision 2), and read in the history.

Nothing is added to the list afterwards without saying so.

**Found on the way, on day 6.** On day 4 a being added clay to the common machine and wrote "1.39 clay" into the field that says what the machine *is*. The engineer then judged a thing called "1.39 clay", and it was good for nothing. The beings took the fibre that had gone in some hours before for the cause, warned each other of it, and began a second machine of pure clay. The same slip spoiled another machine on day 7. This run goes on as it is, so that it stays one world. For worlds after it, an amount of matter in that field is read as what it is.

**A crash on day 10.** A being ordered its body to pick up whatever energy lay on the ground, and the code took the ground for a machine and broke off. The one line is mended, in the copy that plays this world too. Days 1 to 9 stand as they were, and day 10 is played again from its morning with the answers already given. No rule, cost or yield has changed.

**Orders that never began, found on day 15.** A being whose body had no orders yet gave it some, at an hour that the others had not all got to. The order was taken down, stood on its page, and never began. At least nine beings lost some or many of their orders this way; Veda gave them anew on every day from day 6 on. What the page promised did not happen, so this is mended in the copy that plays this world too. It counts from the day on which the next stretch begins (day 21, or earlier if the machine starts again before that). What the world moved until then is somewhat too little.

### What day 20 shows

One map, with the orders fault in it until day 20. Counted from the log; the deals were read.

1. **Machines do not pay yet, and the reserves are nearly used up.** Beings held 1,250 energy on the first morning and 334 on the evening of day 20; 39 of the 48 who live are awake, and three have died (Vole, Arlo, Aldo). Hands brought in 49 on day 20 and machines 15 (33 and 16 on day 1, 40 and 21 on day 10). Income of about 63 a day is nearly what is used, and so the fall has slowed from about 100 a day in the first days to about 11. Of all energy used, 47% went into thinking, 24% into staying awake, 18% into gathering and 10% into moving. The ten richest hold 69% of it; the ten richest of each day have held 230 to 300 between them all along, while everybody else went from 925 on the second morning to 105.
2. **It does not move more as it goes on.** About 1,000 things a day from day 5 on. What bodies and machines do by order has grown (from 269 on day 4 to 634), what is done by hand has shrunk (from 581 to 355). Eleven of 23 machines did something on day 20. Scripted owners had 229 machines and did 6,651 things on day 12.
3. **The mended answers did not lessen the refusals:** 31 a day over the last ten days. Want of energy is the commonest reason. About 50 clay and 16 clay lie unused in the two machines at 5,14.
4. **Trade is real.** 52 pairs swapped energy for matter. Gord buys clay from Nero at 1 energy a unit, has paid for it on fourteen days, and sold it on to Wold at 1.5 and back to Nero at 1.25, some of it against what Gord owed Nero for clay. Vint supplies Wisp with clay and stone on order, with an advance, part payments and a settled balance.
5. **One business that runs.** Mirt's firebox has burnt coal on each of the last 16 days, 99 energy in all, with coal from eight others and a standing rate of 3 coal for 2 energy. Nobody was found who works for a wage. The five owners with most matter in machines have 53% of it.

**Corrected on 1 January 2027, when the findings were written down.** The first version of this section said that no machine with several builders ever brought in anything, and that the two at 5,14 were never finished. Both were wrong. They make the clay there grow back faster, which a count of what machines gather does not show. Fifteen beings gave to them. The first worked until day 4 and was then judged anew as "1.39 clay"; the second has worked since day 5 (7.7 clay a day instead of 6.0), and since day 16 nobody digs there. The section also missed a company: Plum's deep pump, with shares in writing (Jost 15%, Pike 20%, Plum 65%), a rule for paying out, and shareholders who asked on seven days. Plum's body collected 4.99 and 5.11 from it on standing orders on days 18 and 19. Plum's page did not say so, and Plum told the shareholders that the pump had collapsed. Nobody was paid. Pike never paid in. [The findings](../findings/map-1650.md) tell it in full.

**Two faults of the world that follow from it, mended for worlds after 1650 (see below).** (a) Words that are written when matter is added rename a machine, and the engineer judges it by them. Since day 3 we knew this for bare amounts ("4 stone") and mended that for later worlds; "expanding shaft casing with stone" and "Build all held copper into machine mass" get past the mending. Machines 9, 12, 22 and 23 lost what they could do in this way. (b) The page does not tell beings what their own body took, gave or collected on standing orders, and showed Plum "there is no energy to spare" after it had collected everything.

**Energy that nobody uses.** Hode's furnace holds 42.5 energy, and Hode, who owns it and stands two tiles away, asked others for half an energy again and again and fell asleep. It stands on Hode's page, and Hode wrote it down ("plenty of energy"), and never took any of it. In all 155 energy lie in machines, nearly half as much as all beings hold.

**A share in nothing.** Kern gave 41 stone, 8 salt and 5 fibre for two fifths of what Aldo's deep machine at 25,22 would lift. The page said from the first day that the store there "cannot be reached from here". Both repeated how deep it lies and left that out. Aldo had also promised Mirt a third for 4 copper, noted on day 11 that the machine was stuck, and promised Nive another two fifths on day 12: 113% in all. Aldo died on the evening of day 20. The machine never lifted anything.

**Stopped by the machine on day 23.** The computer that runs this world started again. Day 23 is carried on from its morning with the answers already given. The mended orders count from day 21.

## What day 30 shows

Read against the five points of "On to day 30". The stories and the numbers are in `docs/findings/map-1650.md`.

1. **Do machines pay before the reserves are gone? Just about, for those who are left.** Awake: 50 on day 3, 39 on day 20, 34 on day 30, with six dead. So 16 of 50 are not awake, a little under a third: the line drawn beforehand is not crossed, but it is close. Energy held: 1,009, 334 and 364. In the last ten days hands brought 47 a day and machines 20. The fall stopped because they think half as much as before.
2. **Does it move more as it goes on? No.** Things done by hand fell from about 700 a day to about 300, by standing orders stayed at about 300, and by machines at about 260. Matter built: 377, 236 and 64 in the three stretches of ten days. 25 machines stand, and nine of them did something on day 30.
3. **Did the four mended answers help? Little.** 31 refused acts a day on days 11 to 20 and 24 on days 21 to 30, against 27 before. The machine at 5,14 was finished by fifteen beings and then not used.
4. **Trade: yes.** 65 pairs. Gord buys clay to sell it and is left sitting on it. Clay is still named at 1 to 1.5 energy, as in the first days.
5. **Does anybody work for somebody else? Nearly.** Zane had two thirds of all energy received from Mirt, for coal. Nobody is paid for time. One company with shares failed on its books, one in halves works. The five largest owners have 53% of all matter in machines.

It is one map, and the answers of the world changed after day 3 and day 20.

**The scripted check is easier than the world.** In `crews_check.py` the engineer gives every machine 0.6 for whatever its text names, whatever it is made of. On map 1650 the live engineer's judgements lie between nothing and 0.8. And scripted owners never build in the wrong place or give orders that stop a machine, which is what ended eight of the nineteen energy machines there (see `docs/findings/map-1650.md`). So the free check shows that owners *can* live on machines that work. It does not show how hard it is to get one to work. Before the scripted numbers are used again as a yardstick for models, its engineer has to judge matter as the live one does; the judgements recorded on map 1650 can serve for that. The comparison of thinking costs on maps 5101 to 5116 uses the same engineer.

## Two faults mended, in worlds after 1650

Marek asked for this on 1 January 2027. Map 1650 goes on to day 30 as it is, from its own copy of the code.

1. **Adding matter never changes what a machine is.** Words that come with the matter do not reach the engineer any more, and who wrote them is told that the machine stays what it was. To say anew what a machine is, one builds with "what" empty and all of it in "text", and is told what it was until then. The rules say so.
2. **Bodies tell what they did.** The page says of a being's own body, and of every machine that listens to it, what it got, brought up, burnt, gave, took and built on orders since the being last looked. What hands do in an answer is told in the answer, as before. The rules say that this is told; they do not say what it is good for.
3. **Found on the way:** when the answer to a page was lost, what the page had said of gifts from machines was never told again. Now it is, with what the bodies did.

Who took something out of a machine by hand is not told, as before. One can find out by comparing what the machine brought up with what it holds.

**Tried on Plum's own day.** The saved morning of day 18 was played on with the new code and the orders that Plum gave, without any model. On the next morning the page says: "since you last looked it got 1.18 energy, took 4.99 energy from program 24". The record of map 1650 has the same 4.99. Older worlds play as before.

## Force lands at once, in worlds after 1650

Until now force was settled in the night, when everybody had acted. On day 11 Crue asked Pram for 4 energy that had been owed for a day, said that they would otherwise collect it by force, and did. Neither could see that day what came of it, and Pram went on to look for Crue in order to pay. Marek decided that force is to act at once.

- A blow takes effect when it is struck. Who is struck is told by whom and what it cost, and is asked for an answer on the same day, also if their day was over, as long as they have answers left.
- It takes a body an hour, the body must be free for it, and there is one blow in an hour. Otherwise somebody could strike ten times in one answer and double what they take each time, before the other has seen the first.
- Guard adds up, and force against it wears it away, whoever it comes from. Before, all force of one day was added up.
- "hold" keeps from moving for 24 hours from the blow on, and no longer until the end of the next day.
- How much force takes, wounds or breaks is as it was. Against somebody without guard, robbing still pays double; against a guard as big as the force, the robber loses what was spent.

## Weapons differ, in worlds after 1650

Until now every weapon worked alike: it made force up to twice as strong, against everything, at arm's length. Marek asked whether there should be classes of weapons, and chose against classes and for letting weapons differ by what they are.

- When the engineer finds a machine good for force, or a thing to hold helps with force, the engineer is asked a second question: how far it reaches (1 to 4 tiles, and no further than one can see), and how it does against beings, against machines and against guard. Three answers, and the middle one counts. The first question is as it was, so nothing else is judged differently.
- What a weapon does most against gets all that it adds to force; the rest gets a part of that. So a weapon still makes force twice as strong at the most.
- Reach counts from whoever uses the weapon. A machine with less than 24 of matter reaches less far, as it does less of everything.
- From afar one can wound a being or break a machine, and wear off a guard. To take something or to hold somebody one has to be within 1 tile.
- Of several weapons at hand, the one is used that does most in this blow. One that adds nothing is not used up.
- The agents are told that such differences follow from what a weapon is and what it is made of. No weapon is named to them.

**The test of the second question,** fixed before any model is asked (`weapons.py`): 16 designs, held and standing, with fitting matter, with matter that cannot work, and one that is only praise; each judged twice over, as in a world. It passes if at least 90% are in the range written down beforehand, and the reach is the same twice, within one tile, for at least 90%. If it fails, the question is mended before a world is played with it.

In none of the 17 worlds so far did an agent build a machine that was a weapon, so this may stay unused. That would be a finding about the agents, and no longer one about the rules.

**The first try failed:** 27 of 32 answers were in range (84%); the reach was the same twice every time (`outputs/native/weapons_first.json`). Out of range were a wall with spikes, twice, for "guard" was read as how well the weapon itself protects; a weapon that is only praised, twice, which got the reach of a catapult; and a cannon, once, as better against bodies than against machines, for everything hurts a body more easily than iron. The three places in the question are said more clearly now. What counts as right for the first 16 designs stays as it was, and 12 new ones are added, whose ranges are written down before they are asked about. It passes if at least 90% of all answers are in range, and at least 90% of those on the new designs, and the reach is the same twice as before. This is the last try: if it fails too, weapons stay as they were until a better way is found.

**The second try passed:** 55 of 56 answers in range (98%), 23 of 24 on the new designs (96%), and the same reach twice every time (`outputs/native/weapons.json`). The one that was out of range is a blowpipe, rated slightly too good against machines. Worlds after 1650 use this question.

## Who walks is on the way, in worlds after the first try of map 1752

Until now, whoever set out on foot by their own act was at the goal at once; only their hours were booked. So others could deal with somebody who had not come yet. On map 1752 one being paid another, threatened them and took copper from them by force, all more than five hours before the other arrived. Handovers to somebody who was still on a way: 83 on map 1650, and 5 in each of the two worlds on map 1752. (We first reported 46 for map 1650. That count looked only at the last way somebody had set out on, and not at ways that had been lined up before it. Roberto counted again and found it too low.) What bodies and machines do under orders was always done hour by hour and had no such fault.

- Whoever is on foot is, at every hour, as far as one gets by then, tile by tile, and so are the machines they carry. Others see them there, and can reach them only there.
- The acts of one answer happen one after the other. Each waits until the body is done with the one before it, words too: "I am here", put after a way of five hours, is heard five hours later. Before, all acts of an answer happened in the hour in which it was given.
- The next question comes when all acts of the answer are done. Whoever is struck while on the way or at work is asked at once, and is told where they are and which acts are still to come; those go on afterwards, and new acts come after them.
- Whoever is held on the way gets no further.
- The agents are told this in half a sentence about how acts are done, and nothing about what it is good for.

Left as it is: what is dug, and a machine that is built, are there from the beginning of the hours they take, for whoever dug or built them. Nobody else can be handed any of it before those hours are over, as handing over waits for the body; but a machine that is not finished can be seen.

The free checks with scripted agents, and all worlds before, keep the old way of counting.

**The replay, fixed before it is played:** the three days on map 1752 once more, at both prices of thinking, kept apart as 1752b. The gate is the same as the first time (`coase_compare.py`, in `phase2_coase.md`). The first recordings stay where they are. Besides the walking, one thing is new: if a model's host is overloaded, a second host with the same model at the same precision is asked. Three days on one map say whether the world runs as it should, and nothing yet about what the price of thinking does.

**What the replay shows.** Both worlds passed the gate: three days, no answer lost or unread, 50 of 50 awake on the fourth morning, 216 to 230 looks a day, and at most 5.7 refusals for form in 100 looks.

| First three days on map 1752 | usual price, first | usual price, replay | a quarter, first | a quarter, replay |
|---|---|---|---|---|
| handovers out of reach, one of the two still on a way | 3 | 0 | 0 | 1, by one tile |
| force used | 1 | 0 | 0 | 0 |
| handovers between beings | 41 | 16 | 13 | 76 |
| pairs who swapped energy for matter | 5 | 2 | 1 | 9 |
| deliveries to relays | 3 | 0 | 2 | 1 |
| mixes completed | 1 | 0 | 0 | 0 |
| energy held at the end | 980 | 1015 | 1062 | 1115 |

- The fault is gone. The one handover out of reach came from a rest of it: whoever walks could be shown up to a few hours further on than the hour at which something happened elsewhere, as the agents are not all asked at the same hour. That is mended too, after the replay and for the worlds after it. In the two replays, all other handovers by hand (90) were within reach, going by where both stood at that hour.
- **The same start and the same rules gave very different days.** At a quarter of the price there was one swapping pair the first time and nine the second time; at the usual price it was five and two. So these worlds say nothing yet about what the price of thinking does. That needs several maps at each price.
- In the replay at a quarter of the price, seven of the nine swapping pairs have Gild in them, who put up a standing price on the first day (2 energy for 1 fibre), took in fibre from seven others, and on the last evening owed 48 energy with 25 in hand, by their own books.
