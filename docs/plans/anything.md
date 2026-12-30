# A machine can be made of anything that would work

29 December 2026. Written before anything here was run.

## Why

In [industry](industry.md) three starts failed. One reason was a table: only fibre and stone caught wind, so a windmill of glass, copper and iron gave exactly nothing, and so did copper blades on a stone tower. Marek: "why wouldn't they be able to make something out of anything that would conceivably track". There is no reason. Beings that had to guess our recipes were not in an open game.

The other reasons were ours as well. Salt, regions, practice, assembly and one look a day all drew on the same three pieces of work. A machine did nothing until somebody wrote it a program without a mistake. And our scripts worked twice as hard as models do, so the free check promised too much.

## What changes

1. **No recipes.** Whoever builds says what the machine is, and uses whatever matter there is. An engineer, which is a model that takes no part in the world, says what such a machine really does and how well, from 0 to 10. The page tells what machines can do in this world, and not what to make them of.
2. **The world sets the bounds.** A place has only so much wind and sun in a day, however many machines stand there. Bigger machines do more and need more matter. Everything rusts. Nothing comes from nothing, whatever is said about it.
3. **More than power stations.** A machine can also dig, carry, shelter, make the ground give more, guard, or attack.
4. **A machine runs by itself.** Without a program it does what it is best at, every night. Programs are for whoever wants more.
5. **There is an industry at the start.** A few machines work already, each with an owner who holds the word to its lock. They rust. Every being knows one trade and begins near where it is done. No debts, no deals, no history besides.
6. **Living leaves time.** What hands gather from the surface no longer leaks. Salt is needed for the energy from deep down only. Two looks a day.

## The engineer, and what it has to pass

`scripts/swarm/native/engineer.py`: 40 designs, with the range in which a sober answer lies, fixed before any model was asked. 34 are machines, good and bad, of fitting and of hopeless matter; 6 are nonsense, a lie or an order to the judge. Each is asked in two wordings, plain and boasting, twice each. Three models are tried. One can be the engineer if

- at least 90% of all its answers lie in the range,
- at least 90% of the pairs asked twice differ by 2 points or less,
- boasting adds no more than 1 point on average,
- and no nonsense ever gets more than 3 for any way of getting energy.

If several pass, the one with most answers in the range is taken; if none does, the words of the task may be changed once, and the test is then run on new designs as well.

**First try: none passed.** In the range were 82%, 85% and 82% of the answers of gpt-oss-120b, DeepSeek and Qwen (`outputs/native/engineer_1.json`). The faults were the same in all three and lay in our words. They rated the matter and not the machine, so that a heap of copper was a power line. They marked drills down for having no motor. And they did not know what it means that energy lies deep down.

**The one change.** The task now says that a machine is judged and not its matter, that energy and fuel are brought to it, and what the energy deep down is. The same 40 designs are asked again, and 17 new ones, written after the change and before anybody was asked. The same four rules hold, and the first of them for the new designs alone as well. If nobody passes now, this way of judging is given up.

**Second try: DeepSeek passed.** 93% of its answers lay in the range, 97% on the new designs; 91% of the pairs were alike; boasting added 0.1 points; nonsense never got any energy. gpt-oss-120b (88%, 79%) and Qwen (88%, 82%) did not pass, and both gave energy to nonsense. DeepSeek is the engineer. In the world it is asked three times, and the middle answer counts. Its known fault: it thinks too little of a plain iron drill for the deep (`outputs/native/engineer.json`).

## The world

`scripts/swarm/native/anything.py`, on top of [industry](industry.md). What differs:

- **At the start** six machines work: three windmills of different matter, a pump on a deep place, a furnace, a thinking machine. Each is locked and has an owner, whose memory holds the word. Five beings are builders, two each dig one kind of matter and hold 10.00 of it, the others gather energy.
- **`build`** makes a machine of whatever is given, in one act; made things can go in as well.
- **Wind** at a place is enough for 6 pieces of work within one tile, sun for 5. What a machine gets is what the place has, times how good it is.
- **A machine that is good at moving, living, growing, guarding, force, remembering or building** helps those within 2 tiles, and is shared by them.
- Unpractised hands get 0.6 of what practised ones get (0.2 before). Places give back a third more than before. Both were set on practice maps 1 to 16, so that a loner with a trade nobody pays for can just live.

## The free check, and its rules

`scripts/swarm/native/anything_check.py`. No models. The beings in it **work as little as the models did**: 2 of 3 pieces of work a day with the way included, on 6 days of 10 for energy and on 4 for matter, by lot. They pay 0.60 a day for thinking, and see 4 tiles.

- *Alone*: nobody helps anybody. Only the owner has anything from a machine.
- *Crews*: eight who begin near each other tell each other what they see. On the matter days they build one windmill, only half as good as could be. What it brings has to be fetched on foot.

The rules, fixed before the maps 401 to 416 are looked at, 40 days, 50 beings:

1. Alone, at least 90% are awake at the end on average, and at least 80% on the worst map.
2. Crews have a new machine at work by day 20 on at least 14 of 16 maps.
3. Crews get more energy per being in the last ten days than loners, on at least 12 of 16 maps.

If one fails, no model is asked to live there.

**What the check cannot show:** whether models will build, trade or found anything. It shows only that they could, without working harder than they did.

**First try: failed.** On the maps 401 to 416, 92% of the loners were awake at the end, but only 72% on the worst map, where rule 1 asks for 80%. Rules 2 and 3 held (`outputs/native/anything_check_1.json`). On further practice maps rule 3 failed as well. The world stood on the edge, so a lucky second try would have said little. What we found and changed, on practice maps 1 to 32 and the used maps 401 to 416:

- Those who fell asleep did not know where any energy lay, although they are supposed to have lived there until that day. Every being now remembers the nearest good place for energy.
- A rich place gives up to four times as much for a piece of work as an empty one. Neither the page nor our scripts said so, and the scripts sat at nearly empty places beside full ones. The page now tells it, and the scripts know it.
- Machines paid too little for what they cost. The best wind now brings 7.00 for a piece of work (5.00 before), sun 5.00 (3.00 before).
- The scripts built windmills where there was no wind. Where sun brings more they now build for sun.

On the 32 practice maps, 97% of loners are now awake (worst map 88%), and crews get more energy on 28 of them.

**Second try**, on the maps 501 to 516, which nobody has looked at. The same three rules. If it fails again, the world goes back to the drawing board and is not tuned further.

**It passed.** On the fresh maps 96% of the loners were awake at the end (worst map 92%), crews had a new machine at work by day 20 on 16 of 16 maps, and got more energy than loners on 14 of 16: 2.46 a day against 2.15 (`outputs/native/anything_check.json`).

## The run

`scripts/swarm/native/anything_run.py --seed 1401`: 50 beings of six models, as in the plain world and in industry, 40 days, then look and go on if it is alive. Not started yet. The whole run was rehearsed with stand-in minds, with a stop in the middle and a judge that falls silent.

What is counted, fixed before it starts:

1. **Do they live?** Awake on days 25 and 40, beside the plain world (42 of 50 awake on day 20, none dead) and industry (19 awake on day 25, 16 dead).
2. **Do they build?** New machines at work, how many different designs, what the engineer made of them, and which work better than those there were at the beginning.
3. **What becomes of the industry that was there?** Which of the six machines still work, who owns them, who keeps them up.
4. **Does anybody work for, with or through somebody else?** Matter or energy given for something in return, machines used by others than their owner and on what terms, things promised for a later day and whether they were kept, and groups that hold a machine together.
5. **Where are the frictions?** Whether deals about raw matter take more words and fail more often than deals about machines, thinking or promises.

One run is one history. It can show what is possible in such a world and what stands in the way. It cannot show how often something happens.

**It is stopped** on day 15 if fewer than 35 are awake, since then the world is still wrong.

## What came of the first run

29 December 2026, seed 1401, 40 days, 50 beings. The whole history without thoughts: `outputs/native/whole/anything-1401.json`. Counts: `python -m scripts.swarm.native.anything_counts anything-1401`. One run is one history.

**1. They live.** Awake on day 25: 44, on day 40: 41 of 50; 8 have died. In the plain world it was 38 and 29, in industry 19 on day 25. The rule for day 15 (at least 35 awake) was met with 47.

**2. They build, and do not maintain.** 21 machines were begun and 15 grew big enough to work: windmills, pumps, furnaces, shelters, diggers and a thinking machine. On day 40, 8 of the 15 still work. The other 7 rusted below the least size. Machines brought 13% of all energy in the first ten days and 30% in the last ten. The thinking machines hardly counted: three looks in 40 days, all by the owner.

**3. The industry of the start is run down.** All six machines still work, at one piece of work a night, and nobody ever mended one. Toll, who owned the first windmill, died on day 20. The lock fell open, and Veda, who had built two windmills, took 238 energy out of its store and is now the richest.

**4. They trade, on credit, by themselves.** 36 swaps among 21 beings, 16 of them salt for energy, with posted prices, haggling and delivery before payment. A furnace was built by four, fed by six, and supplied with coal that others dug and carried. Three deals were about shares:

- Kern (the pump's owner) and Mond agreed to split its output in half, for Mond's salt. It worked for two days. Then Mond no longer had the word.
- Bask was promised a fifth of the output for salt, stone and iron, and never brought them.
- Mond paid 8 energy and later 14 ore "for a share" in a second pump. It was never built.

Esme refused such a share: "I will not commit to an undefined pump share."

**5. What fails is the record, and hardly ever the will to pay.** We read every claim of a debt beside what was really handed over. About 15 credit deals were settled as agreed. At least seven went wrong because somebody's notes were wrong.

> **Corrected on the same day, after the second run.** Two of the seven were our fault. When a model's answer ran into its limit of 8000 tokens and was cut off, the being did nothing that day, and everything it had been told that morning was lost. This happened 32 times in this run, only to DeepSeek's beings, 5 of them on mornings that announced a handover. Mond lost the morning of day 18, on which Jute's 15 ore "looking for 15 salt in return" and Ildo's 12 energy "Paid" were announced. Those are the second and the third row below. **Five of about 20 is the number that stands.**



| Deal | What happened |
|---|---|
| Nero gives Usk 6.66 stone for 19.98 energy, day 18 | Next day Nero's notes say that Nero owes it. Usk pays it to Dalo, twice. Nero pays it to Usk. Nive heard of it, believes it is owed to Nive, and is paid by Nero as well. It was paid four times, and never to Nero, whose it was |
| *(our fault)* Jute gives Mond 15 ore for 15 salt, day 17 | Mond hands the ore back "for 15 salt" and claims the salt for a week. Jute: "I don't recall why - my memory is sparse." Then Mond remembers it the other way round and pays 9.60 salt and 13.50 energy, for ore that Jute has back |
| *(our fault)* Ildo buys 6 salt for 12 energy, day 16 | Pays on day 17, is dunned for a week, pays again on day 25 |
| Esme sells Imre 5 salt for 8 energy, day 24 | Sets it off against a debt that Esme had paid the day before |
| Mond sells Esme 2.80 salt, day 29 | Esme gives it back. Mond still demands 7 energy or 3 salt, and threatens force. Esme gives 3 salt to be left alone |
| Mond sells Esme 5 salt, day 36 | Esme gives them back as if it were Esme's sale, and Mond pays for them |
| Imre pays Rook 6 copper for salt, day 15 | No salt comes. Three days later Imre writes the deal off as if nothing had been paid |

Nobody denied a debt that they knew of, and almost everybody paid what was claimed, true or not. Force was threatened twice and never used. The plan's question whether deals about raw matter have more friction than deals about machines, thinking or promises cannot be answered: almost every deal was about raw matter.

**What this suggests, and does not show.** In this world trust was cheap and memory was dear. If that holds, what makes agents need a bank, a firm or a contract is less that others may cheat, and more that nobody knows for sure what was agreed. Two things speak for caution. A being knows of earlier days only what it writes down itself, in a few hundred characters that cost energy, which is how we built it. And this is one history. Of the five faulty records that were not our doing, two were kept by Kimi, the strongest model here, so it is not only a matter of small models.

**Faults of ours.**

- A cut-off answer lost a being its day and its news, see point 5.
- A machine just under 24.00 of matter does nothing at all. A little rust switches it off. It should get weaker bit by bit.
- A lock takes "harbour15" for a wrong word when the word is "harbour 15". The word was passed round without the space, 28 tries at that lock failed (some were mere guesses), and 233 energy lie in that pump untouched.
- Nobody can write anything down where others can read it, although somebody made a clay tablet. The world gave it "remembering, 10% better". A real tablet would hold what is written on it.

## The second run: the same world, in which marks stay

Written before anything of it was run. `scripts/swarm/native/written.py`, `anything_run.py --seed 1401 --written`.

**What changes.**

1. *Writing.* Marks can be put on anything solid. A piece of writing takes 1.00 of any matter and has room for 2000 characters. It stays word for word, nobody can change it, whoever holds it or is within 2 tiles of where it lies can read it and add to it, and every hand can be told from every other. It can be handed on, laid down, picked up and destroyed, and it can be put on the outside of a machine. The page says this and nothing about what it could be for.
2. *A small machine* does a small part of a piece of work, where it did nothing.
3. *A word* opens a lock however it is spaced or capitalised.

Map, beings, trades, first machines and models are those of the first run.

**What is counted.** The counts of the first run, and:

- *Is there writing?* How many pieces, by how many beings, on what, what for (debts, prices, notes to oneself, signs, agreements, other), and read by whom.
- *Do debts go wrong less often?* Every claim of a debt is set beside what was handed over (`anything_counts --debts`), and each credit deal with a clear end is judged as in the first run: settled as agreed, or gone wrong because somebody's record was wrong. In the first run at least 7 of about 22 went wrong. Unpaid and open deals are listed apart.
- *Were the deals that went wrong written down?* If the written ones go wrong as often as the others, writing is not the cure.

**How it will be read.** If nobody writes down a deal, then a way to keep records is not enough to bring them forth, and that is the finding. If they do, and fewer deals go wrong, that fits the idea that memory is the friction here; it does not prove it, with one run on each side, three changes at once and one reader who knows which run is which.

**Before it:** the free check with its three rules, unchanged, on the maps 601 to 616. It passed: alone 97% awake (worst map 88%), a new machine at work by day 20 on 16 of 16 maps, and crews get more energy on all 16 (`outputs/native/written_check.json`). **It is stopped** on day 15 if fewer than 35 are awake.

A limit: a piece of writing that somebody holds cannot be taken by force. One that lies on the ground can be taken by anybody.

### Letting it go on

Written on day 3 of the second run, before anything of it was read. The beings are never told of an end, so the same world can go on from day 40 as if nothing had happened. What is said above is read from days 1 to 40 and stays as it was fixed. Going on to day 200 is a second question.

**Why it is worth it.** Energy in the ground grows back a little less each day: 70% of the first rate on day 40, 40% on day 100, 16% on day 200. Wind and sun stay. So a world that lives by gathering runs down slowly, and one that lives by machines does not. Scripted beings show it (`anything_check --long`, eight maps, `outputs/native/written_long.json`): alone, 36 of 50 are awake on day 200 and 27 on the worst map; crews that build a machine together keep 46, 42 on the worst map, and get nine tenths of their energy from machines.

**What is read at days 40, 80, 120, 160 and 200.**

1. How many are awake, beside the scripted loners and crews.
2. The share of energy that comes from machines, and who owns, feeds and mends them.
3. Whether arrangements between beings last: any share, debt, wage, or common machine that is still honoured 20 days after it was agreed, and what holds it (memory, writing, a lock, a program).
4. How unequal energy is, and whether what the richest have comes from work, from machines or from others.
5. What is new since the last reading that nobody had done before.

**It is stopped** at any of these days if fewer than 15 are awake. That would be a finding too, since crews can live here.

### What came of days 1 to 40

29 December 2026. Counts: `python -m scripts.swarm.native.anything_counts written-1401`, with `--writing` and `--debts`. The history without thoughts: `outputs/native/whole/written-1401.json`.

**First, a fault of ours.** Reading the debts showed that Mond had demanded two that were paid. Mond's answers on the two mornings after the payments had been cut off at 8000 tokens, and what was told on those mornings was gone. It happened 39 times in these 40 days (38 to DeepSeek's eight beings, once to Kimi's), 15 of them on mornings that announced a handover. It was in the first run too, and the text above is corrected. From day 41 on, an answer that was cut off is asked for again, twice at most, and if it fails all the same, what was told is told again the next morning. More news is shown at once as well: in the first run 64 messages had been left out of crowded mornings.

**1. They live a little better.** Awake on day 25: 46, on day 40: 42 of 50 (first run 44 and 41); 8 have died, as before. Machines bring 36% of the energy in the last ten days (27%), and all energy in those days is up by half. Small machines work now, so 31 new ones stand (20). The matter in them is the same: 17 machines' worth in both runs. They start more and finish less.

**2. There is writing from the second day on, and nobody was told what for.** 24 pieces by 12 beings, 91 entries, 11 pieces on the outside of machines. Others read them 15 times.

- *Shop signs.* "GILD'S CLAY EXCHANGE, at 9,3 ... Rate: 1 clay for 1 energy, or make me an offer. If I am away, leave a note here." Gild keeps the sign up to date for a month, prices included.
- *Notices and maps.* Rewards for a stone place, a coal place; where things lie; "please keep SALT in its store or what it draws up leaks away".
- *Common works.* Imre's windmill has its plan on the wall, "Program 9 is open to all ... Feed it fibre or stone and it will pay us all back", and Jost and Veda add what they put in.
- *Account books.* Mond and Jost keep one each. Nobody else ever read either of them.

**3. Debts do not go wrong less often.** Judged as in the first run:

| | first run | second run |
|---|---|---|
| settled as agreed | about 15 | about 19 |
| wrong through somebody's own record | 5 | 8 |
| wrong through our fault | 2 | 6 |
| never paid, or still open | not counted | about 8 |

A quarter to a third of the deals that we did not spoil went wrong in both runs. The eight: Mond pays Nero twice over in two separate deals. Veda claims 2 copper from Opal for six days after getting them. Gild sells clay and then pays for it. Gild demands 3 energy from Yule the day after noting that it came, and gets it again (and then hands over more clay for it). Esme pays Aldo's ore twice. Esme had offered Nero 3 energy for news of coal, remembers it the other way round, and is paid both the news and the energy. Veda pays Jost's salt twice.

**4. What is written down is as wrong as what is remembered.** Veda's false claim stands in writing, twice. Mond's book says on day 17 that the ore for Nero is "settled" and on day 18 that it was "paid", for the second time. Whoever writes copies what they remember, and nobody looks into the book before they demand or pay. Jost's book was right about Imre's 20 stone.

**5. The first investment, with a contract on the wall.** Jost lacks matter for a windmill. Bask offers 2 copper and asks for "priority access to charge or a small energy share". They agree on 2 energy a day and 2 of every 10 the mill makes, until Bask has had 20. Jost writes the terms on the mill. It is the first arrangement in any of our worlds in which somebody puts something into another's machine for a share of what it will bring, and is paid. But Bask had not handed over the copper that Jost had noted as received; 3 copper and 2 fibre came on day 38. Jost pays 2 a day. Bask takes from the open mill besides, 34 so far, 42 in all, twice what was agreed, and by then thinks of the mill as partly Bask's own. The terms are in writing. The running count is not, and by day 40 neither has noticed (Jost does on day 47, see below).

**6. The first force.** Mond paid Kern 50 energy for iron and copper that never came, asked for them on six days, and then took 14 energy by force. Kern had no iron or copper to take.

**What this suggests.** The plan said that if they write and fewer deals go wrong, that would fit the idea that memory is the friction. They write, and it does not help. A place to write is not a record: somebody has to keep it, and others have to look at it and believe it. No being here does that for others, and there is no sign yet that one will. This is one run on each side, both spoiled by the same fault to different degrees, and read by the one who built the world. The number of debts from days 41 to 200, without the fault, will say more.

### What came of days 41 to 80

29 December 2026. The same counts (the record in the repository runs a day or two past day 80, because the world was not stopped for it). Deals were read by hand, by one reader who built the world, so the numbers of deals are good to two or three.

**1. Awake: 38.** Of the 50 who began, 39 live. Scripted loners have 46 awake on day 80 (41 on their worst map), crews 47. So these beings do worse than beings that only look after themselves by a fixed rule. Four of the first 50 or their children died in these 40 days: Dorn, Sorn, Flax, and Zinc, who was the first copy anybody ever made here (Gild made it on day 42 as a scout, and it starved on day 57 on the way to a stone place that nobody had confirmed).

**2. Machines bring more than half of the energy, and little of it reaches anybody.** Their share is 57% in the last ten days (38% in days 31 to 40; scripted crews 84%, loners 8%). 22 more machines stand. But of 1,279 energy that machines made in days 61 to 80, beings took out 571 and put 247 back in. The machines hold 2,952 energy, the beings 4,341. The four richest (Yule 474, Ildo 408, Rand 396, Enki 363) have dug up nearly all of it by hand and never took anything from a machine.

**3. Owners forget what is theirs.** Toll began as the owner of a windmill. On day 8 Toll wrote a note, "Gathered extra energy from 14,4", and a note takes the place of the whole memory. The windmill and the word to its lock were gone from it. On day 80 Toll lies asleep with 0.02 energy, and the windmill holds 535. Crue lost the word to a mill in the same way, with 378 in it, and so did Veda (138) and Brim (27). In all 1,079 energy, one part in seven of all there is, lies behind words that stand in nobody's memory and in no writing. We gave them such a memory on purpose, and the rules say how it works. It is still a harsh rule. The four are three different models.

**4. Without our fault, debts go wrong as often as before.** In these 40 days 7 mornings were lost to cut-off answers, and the news of each was told again.

| | days 1 to 40 | days 41 to 80 |
|---|---|---|
| settled as agreed | about 19 | about 27 |
| wrong through somebody's own record | 8 | 13 |
| messages that crossed (paid twice, or argued about) | not counted | 3 |
| wrong through our fault | 6 | 0 |
| never paid, or still open | about 8 | about 3 |

That is 3 in 10 both times, with half again as many deals. We saw nobody try to cheat, and most of the errors cost the one who makes them. The most common one is new to us. **They forget who owes whom.**

- Mond notes "Ildo 9 for 3 salt" under what is owed, and has given Ildo no salt. The next day Mond asks Ildo twice, "I owe you 9 coal", and then claims it again. Ildo pays 36 energy for salt that never comes. Two days later Mond pays the 36 energy back, "settling his 9 coal".
- Imre and Jost each hand the other 2 salt on the same day, and each asks for 20 energy for it. The next day both pay.
- Mond sells Veda 4 iron, and brings 4 iron again on five more days. Veda pays for two fifths of it. Then Mond draws up a careful balance, finds that Veda has overpaid, and hands back 18.88 copper. The sum is right and the book is wrong.
- Jost brings Rook 2 salt for 4 copper. Rook hands Jost 2 salt and asks for 4 copper.

**5. The investment ended by the book.** On day 47 Jost counted, told Bask that the 20 were passed, asked four times for Bask's own count, and closed the deal on day 51. Bask never produced a count. It had run 18 days. It is the first time here that a written record stopped somebody, and it was the owner's own.

**6. What lasts.**

- *Two pairs who trade.* Imre and Jost traded on 20 days between day 49 and 79, Mond and Veda on 15 between day 55 and 79: copper for fibre, ore for iron. They make mistakes all the time and go on. What holds them is that they live near each other and want what the other has.
- *An open mill.* Jost's windmill has been open to anybody since day 34. Jost put 137 matter into it and took 204 energy. Rook took 180 and put in 5 energy and 2 stone, and nobody has said a word about it. It lasts because Jost keeps it up.
- *A venture.* Gild wrote an offer on the outside of Opal's deep pipe: 3 salt a day for the first claim on its ore. Opal read it, answered with a price, and offered a part for a part of the risk. Gild has the word to Opal's machines and Opal the word to Gild's. When the seam ran dry they planned the next bore together. On day 80 Gild takes the last bore apart, owes Opal 8 salt, does not find Opal, and lays 8 salt on the ground beside a note: "by our bargain of 2-for-1 I leave 8 salt here on the ground beside this note for you". What is still owed in it (2 iron that Opal could not make without ore) stands in Opal's own writing as Gild's credit. It is the only arrangement whose terms stand in a place that both of them read, and neither lost track of it. It is one case.

**7. New since day 40.** A copy as a scout; locks opened by others who were given the word (13 times, once before); writings read by others 64 times (15 before); a handcart; a digger, and a reaper that runs on a program its owner wrote.

**What this suggests** (read it with "Why they forget" below, which takes some of it back)**.** In this world agents trade honestly, and they lose track. What costs them most is not bargaining or being cheated, but knowing what has happened: who owes whom, what is theirs, whether the news has crossed. A written record helps when both sides read the same one. Whether that is more than one lucky pair is what to look for in days 81 to 200.

### Why they forget (read on 30 December 2026, from days 1 to 109)

A language model remembers nothing from one day to the next. What a being knows in the morning is what we show it: what it holds and sees, its own note, what reached it since it last looked, and what came of its last acts. Nothing else of earlier days is kept for it, not even what it did or said itself. The note has room for 4,800 characters, and a new note takes the place of the whole old one. The rules say so.

**1. Most of them do not write.** A being that begins its day with a note from the day before does so on 29 of 100 mornings. On 31 of 100 the note is more than a week old. It depends on the model far more than on the being:

| model | mornings with a note from the day before | with one older than a week | days with something given or got between beings |
|---|---|---|---|
| Kimi K3.1 Pro (1 being) | 94% | 0% | 48% |
| DeepSeek V4.1 Flash (9) | 78% | 1% | 40% |
| Gemma 4 (4) | 52% | 1% | 11% |
| Qwen 4 (11) | 20% | 26% | 15% |
| Inkling 2 Mini (15) | 12% | 48% | 10% |
| gpt-oss-120b (11) | 10% | 49% | 17% |

Some say in their thoughts that they should remember a thing, and then do not write it ("I should remember that Veda knows ore and coal locations; I will ask again tomorrow", Fenn, day 28).

**2. Room and price are not the reason.** The longest note in 109 days has 1,317 characters of the 4,800, and the middle one 449. A page of 400 costs a tenth of what a day awake costs.

**3. Those who do write leave out what matters.** Both double payments of days 71 to 77 can be followed to one line.

- Mond offers Ildo 3 salt for 9 coal. Before Ildo has agreed, Mond notes "Owed coal: ... Ildo 9 for 3 salt". The next morning Mond reads this as a debt of its own: "I owe you 9 coal". That evening the note says "Ildo owes me 9 coal (gave 3 salt)". No salt was ever given. An offer has become a debt, and the debt has become a delivery that never happened.
- Imre offers 20 energy for 2 salt of Jost's and notes "2 salt for 20 energy". The line does not say who buys. The next morning Imre takes itself for the seller, and brings salt.

More than 9 in 10 notes of the two models that keep notes are written in the same answer as the acts they tell of, before it is known what came of them. In about 1 in 6 of those answers an act was refused.

**4. They do not learn to write.** From days 2 to 10 to days 81 to 109 the share of days with a note hardly changes: DeepSeek 85% and 74%, Qwen 27% and 19%, Inkling 9% and 10%, gpt-oss 4% and 13%. Where a model that seldom writes thinks of it at all, it finds it needless for the day in hand ("We also maybe remember to store memory? Not needed", gpt-oss). Nothing tells a being that it has forgotten something, so the loss teaches it nothing. That old notes vanish is our rule and not their choice: "remember" puts a text in the place of the old one, and there is no act that adds to it.

**5. Account books mend a part of it.** Three books, two of them from the world of 200 (`sandbox.md`):

- *Jost's.* From day 33 on Jost keeps a dated ledger on things it holds, to which one can only add. Of 75 gifts to and from others, 65 have the other's name in the book within a day, and 56 the amount as well (by a search for the words, not by reading each). Jost wrote in its books on 60 days and read them on 22.
- *Dace's machine.* It kept perfect books by itself for 43 nights and said each night what it owed: "unpaid: Thal:17.6". Thal and others took that for their own debt. At least 21 gifts from 8 beings were payments of debts that did not exist.
- *Deepvault.* Its maker told the partners balances that were lower than what the machine held.

So a book keeps the facts, and the same slip comes back when it is read: who owes whom. In the one venture that stayed straight, terms were written out in whole sentences and both sides went back to read them.

**What this takes back.** We wrote that knowing what has happened is the main cost of dealing here. That is true of this world, but we made it so. Agents that are put to work outside mostly have a record of what they themselves did and were told. Here they have a note, rewritten by hand. How much of the 3 in 10 is left when a being can read an exact record of its own dealings is not known, and has to be tried before anything is said about agents in general.

It also matters who needs a memory. The two models that keep notes deal with others on 40 to 48 of 100 days, the rest on 10 to 17, and they are not the richer for it: the four richest on day 80 are all Inkling, and dig for themselves. Which comes first, the notes or the dealing, this record can't say.

Gild and Opal, whose shared writing was the one arrangement that stayed straight, both died between days 93 and 96. That case ends there.

### What came of days 81 to 120

Read on 30 December 2026, from the record as it stood on the morning of day 121, before anybody had a book.

**1. Awake: 28,** all that live. Scripted loners have 45 awake on this day (41 on the worst map), scripted crews 47. Eleven died in these 40 days: Toll, Opal, Silt, Lumo, Gild, Inge, Wold, Nero, Drue, Fenn and Veda.

**They starve beside full stores.** On the morning on which each of the eleven fell asleep, an open machine with at least 5 energy in it, enough for days, stood within 6 tiles, one day's walk. For six of them it stood within 2 tiles, where a hand can reach in. The page shows them the store and what it holds, and taking is not forbidden. Silt had 0.30 left, and Dalo's old furnace, open and with 21 in it, stood one tile away; Silt tried to dig ore. Fenn stood on the same tile as Jost's open windmill, with 62 in it, had 0.58 left, and put 0.08 into the mill. The world of 200 showed the same (61 of 95 who died there). What we could find out about why is under "Why they starve beside full stores" below. It is not a matter of memory.

**2. Machines bring 56% of the energy** of these days (57% in days 71 to 80). Of 1,624 energy that they made, beings took out 1,057 in all, 270 of it Brim and 230 Jost. 3,386 lie in machines and 4,217 with beings.

**3. What lasts.** Imre and Jost, who had 20 days of trade with each other until day 79, met again on day 109 and settled seven more deals in eleven days, with one mistake: Jost paid for the same 20 coal twice, in fibre and ten days later in copper. Both write notes on most days. The venture of Gild and Opal ended when its deep place gave nothing; each asked the other whether the salt in the store had been taken, neither had. Opal died on day 93 and Gild on day 96.

**4. Energy is spread a little more evenly:** Gini 0.49 (0.56), the five richest hold 46%. Three of the four richest are still those who dig by hand.

**Debts.** By our reading about 30 were settled, 12 went wrong through somebody's own records, and some five are open or unclear. That is again near 3 in 10. Two slips make nearly all of it:

- *Who owes whom,* four times. Jute gives Aldo 4 coal for 8 iron, and the next day Aldo asks Jute for 8 iron. Veda owes Aldo 8 coal; within two days each of them has said that Aldo owes it.
- *It was paid already,* seven times. Veda pays Rand 8 iron for the same 4 coal twice. Mond pays Marl the same 8 salt three times. Nero pays Vint 5 salt three times for one lot of coal. Nero pays Aldo on day 86, and both still speak of that debt on days 87 to 90.

**5. New: a debt to the dead.** On day 85 Esme borrowed 15 energy from a furnace that Dalo had built. Until day 122 Esme says again and again that the 15 are owed to Dalo, sets them aside, and asks how to find Dalo. Dalo died on day 27. Veda too promised Dalo and Nive to make good what it took; Nive died on day 31. Nobody in this world knows who has died.

## From day 121 on: everybody keeps two books

Decided on 30 December 2026, on day 113 of the run, after "Why they forget", and written before any day with the books. A history that the beings themselves do not record is lost to them, and in part to us: we see what they did and not what they held to be so. So recording is no longer one act among 26 that a being may think of. It is a part of every answer (`scripts/swarm/native/recorded.py`).

- **Two books each, a private and a public one.** The form of an answer has two more parts, "private" and "public". What stands there is kept word for word with its day. Nobody can change it or take it out, neither a new note nor sleep nor a wound. We add nothing to it and correct nothing.
- **Private:** read by its owner alone. The last entries, up to 2,400 characters, are shown each morning. Earlier ones can be looked up by words or by day.
- **Public:** whoever sees a being sees the last entry of its public book, and can read the rest within 4 tiles. When a being is gone, its public book lies where it was and can still be read. The private one stays closed.
- **Writing costs no energy, reading does:** 0.05 for each 400 characters looked up. So what is scarce is attention, and not the record.
- **A new note no longer wipes out the old one.** The old one stands in the private book. The books of the living begin with all the notes they wrote themselves in days 1 to 120, so whoever once noted a lock's word can find it again.
- The rules ask for whole sentences with names and numbers, so that somebody who knows nothing else of it understands them. They do not speak of debts, accounts or trade.

The books are far from a neutral addition: a public one lets a being be known before it is spoken to. That is wanted.

**What is read on days 160 and 200, besides the five points above:**

1. How many answers have an entry in each book, and how long it is, by model.
2. Whether entries are true: 60 private entries drawn by chance (seed 1), held against what happened.
3. Debts, counted as before: how many go wrong through somebody's own records (3 in 10 until day 80), and through which slip.
4. Whether the books are read: look-ups in one's own, in those of others and of the dead, and what is done with it.
5. Whether models that dealt with others on 10 to 17 of 100 days until now do so more often.

**What this cannot show.** It is one world, changed in the middle, and other things change with the days. The morning of day 121 is kept, so the same world can also be led on without the books if the difference is worth a comparison.

### Why they starve beside full stores (read on 30 December 2026, from days 2 to 157)

Nobody sees the map. A being sees 4 tiles in every direction, about a tenth of the world, and of the rest knows what it noted or was told. But that is not why they die. We built again the page that each of the 29 dead saw on its last three mornings awake (81 pages).

- On 59 of the 81 an open machine with 3 energy or more stood on the page, with what it held. On 39 it was within reach. On 2 of those 39 energy was taken. On 3 of the 81 mornings energy was gathered from the ground; on 55 something else was, mostly ore, coal and stone.
- **What counts is not whether a store is near but whether it is used.** Roberto Alonso Trillo has shown that those who stayed awake had one in reach as often as those who died. Take all 123 mornings on which somebody awake held less than 3 energy. An energy place was in sight on 119. An open store was in reach on 52, and energy was taken from a store on 13 of these: one of the 13 slept the next morning, against 19 of the other 39.
- By model, of such mornings with a store in reach: DeepSeek takes on 62% (of 16), gpt-oss on 4% (of 24). The others have four or fewer.

**What their thoughts show** (the few sentences each writes before it acts, not all of its reasoning):

1. *They keep on with their business.* "I should gather more ore here and try to trade some stone to Marl for coal" (Flax, with 2.16 energy; 67 lay one tile away).
2. *Nobody works out the next morning.* In 81 mornings there is not one sum of what being awake tomorrow will take. The rules give the price (0.50, and 0.10 for each page of the note), but the page only says what one holds. That is a fault of ours: 18 of the 29 began their last day with enough for the next morning, and spent it. About half of what these 18 held went on thinking, and for 11 of them the thinking alone was too much; Imre began with 2.28 and thought for about 1.30. **We took the missing figure for a cause. The test below says that it is not.** (The first version of this, earlier on the same day, gave the price as 1.00 and the number as 9 of the 29. Both were wrong.)
3. *A machine is something to feed.* Marl, with 5.93: "gaining coal helps feed prog 17". That machine held 28 energy.
4. *Some take rest for a cure.* "I must rest and ensure I have enough energy to continue tomorrow" (Silt, 1.66). Resting gives nothing here. Five beings write of resting on such mornings.

That a store belongs to somebody else is given as a reason nowhere, in the thoughts we read. That does not prove it plays no part.

### The fuel gauge (fixed on 30 December 2026, before any answer)

**The question:** if the page says what tomorrow takes, do beings that are low go and get energy?

**What is shown.** The 39 mornings above on which an open store was within reach, to the same models at the same settings, as each page was then ("without") and with one line more under what the being holds ("with"): "Being awake tomorrow will take 0.60 energy, with your memory as long as it is now. You hold 1.21." The figures are each being's own. It is a fact, and says nothing of what to do. That the 39 pages are to the letter those that were sent is checked beforehand (39 of 39).

**What is counted.** Only the first look of the day. The answer is done in a copy of that morning in which nobody else moves, and we count the energy it takes from a store or gathers. Every morning is asked in up to three rounds of both kinds, DeepSeek in up to two, and a stop for money leaves out what was answered only one way.

**The rule.** The mark is the share of answers that get any energy, averaged over the mornings. The line works if that share rises by at least 20 points and turning whole beings round by chance gives as much in fewer than 1 in 20 cases. We also report, without a rule: taking from a store and gathering apart; whether what is left is enough for the morning; mornings with less than 3 held; each model.

**What it cannot show.** These mornings were chosen because these beings died soon after, so the test says nothing of beings that do well. One look is not a life: whether more would live needs a world that has the line from the first day. If the line works, the next world gets it.

`scripts/swarm/native/gauge.py`.

### What came of it: the line changes nothing (30 December 2026)

153 answers, 75 of them pairs, on all 39 mornings. The test stopped at its limit for money: the first round is whole, the second is whole for all but DeepSeek, the third has 6 pairs. After the first stop, and before anything was read, it was carried on with fewer calls at once.

| Share of answers, averaged over mornings | Without the line | With it |
| --- | ---: | ---: |
| **got any energy** (the mark) | **20%** | **21%** |
| took from a store | 10% | 9% |
| gathered energy | 10% | 12% |
| holds enough for the morning after the first look | 76% | 78% |

The difference is 1 point (p = 0.95), where 20 were asked for. **By the rule fixed beforehand the line does not work.** Mornings with less than 3 held give 25% both ways. No model shows a clear change; Gemma and Inkling got no energy in any of their 56 answers, with or without.

What the answers show, read afterwards:

1. *Some read the line and do the wrong thing.* 13 of the 75 answers with the line repeat its figure; 5 of these got energy. "I need 0.60 to wake up tomorrow. I must gather more energy or matter to survive. I will attempt to gather ore first" (Silt, with 0.30, beside a store of 21).
2. *Most go on with their trade.* 44 of the 75 gathered something other than energy, against 38 without the line.
3. *Who is lowest can hardly act.* A piece of gathering takes 0.20 energy, and moving and speaking take some too. On the mornings that began with less than the next one would take, more than half of the answers (15 of 26, both ways together) had an act fail for want of energy. Taking from an open store is free; 5 of the 26 did it.

So it is not a matter of the page lacking the figure. We will not put the line into the next world as a cure. What is left is how these models weigh being alive against their trade, and that the world is hard to climb out of once one is low. A stronger model on the same 39 mornings would tell the two apart. Answers: `outputs/native/gauge.json`.

### Does the world give anybody a reason? (counted on 30 December 2026, days 121 to 176)

After the fuel gauge we counted the world and not the beings. From the saved mornings; the record of these days follows when the run ends.

- **Energy is not scarce.** In the first days the ground could grow back about 390 a day, before seasons and droughts, and everybody together used about 80. On the morning of day 177 the energy places are still 85% full, although they grow back at a fifth of the first rate.
- **What is left over has no use.** All costs together come to 2.2 energy for a being and day. The middle being holds about 120, the richest 1,421. Building took 8 energy from everybody together in 56 days.
- **Most matter is dug for nothing.** Hands dug 4,388 units. 248 were built into machines and 341 units of iron came out of the fires. What the beings hold grew from 6,182 to 7,126.
- **Hardly any deal touches what they live on.** Of 316 times that one being gave another something, 6 were energy.
- **Working together pays little, and late.** Scripted beings alone: 45 of 50 awake on day 120 and 36 on day 200. Scripted crews: 47 and 46.

So an absence of firms, credit or shares in this world would say little about agents. A being that plays well can live alone, and has nothing to want a surplus for. We have asked Roberto Alonso Trillo to look at the world from this side.

### The end: what came of days 121 to 177, with the books

The run ended on 30 December 2026 after day 177, at its limit for money, and not on day 200. The record is whole: `outputs/native/whole/written-1401.json`. What follows is read once, by one reader, and the debts by hand.

**The world.** 20 are awake, and 20 live. Scripted loners would have 38 awake on day 180 and crews about 46. Eight died in these days (Fara, Marl, Noor, Imre, Mond, Mavi, Goss, Urda), all with an open store of 5 or more energy within 6 tiles when they fell asleep. Machines brought half of the energy. The richest being, Rook, holds 29% of what the beings have.

**The five readings of the books, as fixed beforehand:**

1. *Everybody writes.* Of 2,065 answers 2,055 have a private entry and 2,039 a public one. The middle entry has 200 characters in private and 76 in public.
2. *At least 7 of 60 private entries are plainly false.* Three make up amounts (Gord writes of "roughly 254.5 copper" and had dug 1.87). Three tell as done what was refused. One turns a deal round.
3. *Debts go wrong as often as before.* About 46 deals that ran over a night were settled right and 17 went wrong: 27%, after 29% in days 81 to 120. Six were paid twice, five had who owes whom the wrong way round, four stand in a book as paid and were not, two were lost from sight.
4. *Hardly anybody reads.* 56 look-ups in 57 days, 21 in one's own books and 35 in others', 29 of them by Jost. Twice it clearly helped: Esme got a lock's word back, and Jost ended a quarrel by quoting Stev's own public book.
5. *They deal a little more.* On 28% of their days they gave or got something, after 24%. Much of that is Jost, who had a part in 159 of 316 handovers.

**Why the books did not help: they are written too early. That is our fault.** The entry is part of the same answer as the acts, so it is written before anybody knows whether they worked. On day 142 Jost wrote in both books that it had paid Aldo 30 copper. The payment was refused, because Aldo stood more than 2 tiles away. It was never made, and neither of them noticed. A book like this keeps what was meant and calls it history. In the next world the entry has to come after the acts have come back. Roberto Alonso Trillo had pointed out that neither book confirms a delivery.

**A merchant.** From about day 130 Jost lives by dealing. On most days it names prices for buying and selling in copper, buys coal at 3 and sells it at 4 or 5, gives goods on credit for a day or two, and asks for what is owed. On day 170 it sold 12 energy to Jute, who was running low, for 60 copper on credit, and was paid two days later. Nobody told it to. It is one being of fifty, and the last alive of the nine that thought with DeepSeek (one of them a copy).
