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

**5. What fails is the record, and hardly ever the will to pay.** We read every claim of a debt beside what was really handed over. About 15 credit deals were settled as agreed. At least seven went wrong because somebody's notes were wrong:

| Deal | What happened |
|---|---|
| Nero gives Usk 6.66 stone for 19.98 energy, day 18 | Next day Nero's notes say that Nero owes it. Usk pays it to Dalo, twice. Nero pays it to Usk. Nive heard of it, believes it is owed to Nive, and is paid by Nero as well. It was paid four times, and never to Nero, whose it was |
| Jute gives Mond 15 ore for 15 salt, day 17 | Mond hands the ore back "for 15 salt" and claims the salt for a week. Jute: "I don't recall why - my memory is sparse." Then Mond remembers it the other way round and pays 9.60 salt and 13.50 energy, for ore that Jute has back |
| Ildo buys 6 salt for 12 energy, day 16 | Pays on day 17, is dunned for a week, pays again on day 25 |
| Esme sells Imre 5 salt for 8 energy, day 24 | Sets it off against a debt that Esme had paid the day before |
| Mond sells Esme 2.80 salt, day 29 | Esme gives it back. Mond still demands 7 energy or 3 salt, and threatens force. Esme gives 3 salt to be left alone |
| Mond sells Esme 5 salt, day 36 | Esme gives them back as if it were Esme's sale, and Mond pays for them |
| Imre pays Rook 6 copper for salt, day 15 | No salt comes. Three days later Imre writes the deal off as if nothing had been paid |

Nobody denied a debt that they knew of, and almost everybody paid what was claimed, true or not. Force was threatened twice and never used. The plan's question whether deals about raw matter have more friction than deals about machines, thinking or promises cannot be answered: almost every deal was about raw matter.

**What this suggests, and does not show.** In this world trust was cheap and memory was dear. If that holds, what makes agents need a bank, a firm or a contract is less that others may cheat, and more that nobody knows for sure what was agreed. Two things speak for caution. A being knows of earlier days only what it writes down itself, in a few hundred characters that cost energy, which is how we built it. And this is one history. The faulty notes were DeepSeek's in five of the seven cases and Kimi's, the strongest model here, in two, so it is not only a matter of small models.

**Faults of ours.**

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
