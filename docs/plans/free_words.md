# Words are free, and the worlds are larger

Written on 31 December 2026, before any model has lived in such a world. Code: `scripts/swarm/native/free_words.py`. Tests: `engine/tests/test_native_free_words.py`.

## Why

Marek: information is not cheap enough, neither to log nor to work with on message boards. The record of map 1502 bears this out. In 41 days fifty beings wrote 4,606 entries in their books, looked something up 90 times, wrote 39 times on something others could read, and read such a thing 26 times. Our rules were the reason:

| | Until now |
|---|---|
| A text of 1,200 characters on a tablet | 0.60 energy, and once more as "thinking" by its length. A day awake is 0.50 |
| Keeping a note | 0.10 a day for each 400 characters. One being died beside its furnace, which held 7.70 energy, for want of exactly this 0.10 |
| Reading a tablet, a public book | from 2 tiles away, from 4 |
| Room on a tablet | 2,000 characters, then it is full |
| Speaking to somebody by name | 4 tiles |
| Words that reached a being overnight | the last 24, the rest was lost |

An economy of agents would have none of this. What stays dear in it is matter, and that is the difference our question is about: dealing that is costly near the ground and nearly free above it.

## The change

1. **Saying, writing, keeping, reading and searching take no energy,** and the length of what is written no longer counts as thinking.
2. **Anybody can begin a writing.** It lies nowhere, belongs to nobody and never gets full. Anybody can read it and add to it from anywhere. Nobody can change or remove what stands there. Each line has its day and its writer.
3. **What is new is told.** Each morning and with each later answer a being sees the new lines in the writings it began, read or wrote on, and which writings others have begun since yesterday. Who is named in one is told.
4. **Everything public can be searched:** all writings and all public books at once, by words.
5. **Words to one by name reach them anywhere.** Words to all still carry 4 tiles.
6. **Programs can write and read too,** so a machine can keep a log.

Unchanged: matter and energy are handed over within 2 tiles and carried on foot. Thinking costs energy, building takes work, and nothing enforces a promise. The rules say what writing does and not what it could be good for: there is no word in them of boards, ledgers, prices or contracts.

## Two hundred beings

`--people 200` begins with four times as many, in the same mix of models. The land, the matter and the stores grow with them: 57 by 57 tiles instead of 28 by 28, and 8 stores instead of 2. Each being has about 10 others within hearing at the start, where it had 6. The middle way to salt is 9 tiles instead of 6, so more has to be carried or bought.

**The free check,** scripted beings on 16 new maps (967 to 982), by two rules of [shared_ground.md](shared_ground.md):

| Rule | Needed | Came out with 200 |
|---|---|---|
| 2 Together beats alone | 12 of 16 maps | 16 of 16, 3.43 against 1.16 energy for a being and day |
| 4 Not the end of everybody | half awake on day 100, a quarter on the worst map | 77%, 65% |

The other rules were not run again. These scripted beings do not use words, so the check says that the larger ground bears life and not that free words change anything. All older worlds play out word for word as before: six worlds of 10 days with stand-ins are the same with the old and the new code.

## The runs

Maps 1601, 1602 and 1603, 200 beings, 100 days, with rivalry, the clock and free words:

`scripts/in_docker.sh python -m scripts.swarm.native.anything_run --ground shared --live --words free --people 200 --seed 1601 --days 100 --cap ... --spend-approved`

The world is then called `free-live-shared-1601-of-200`. The same command goes on where it stopped.

**After three days, look before going on.** Stop and tell us if more than one answer in twenty cannot be read, or if the check of the books fails. No other result is a reason to stop.

## What is counted

By `anything_counts`, `whole_record` and the measure in Roberto's GROUND.md, as they stand:

1. **Do they use it?** Writings in several hands, lines read by others, searches that found something, and how many beings ever wrote where all can read.
2. **Trade.** Matter against energy, how many beings take part, and how far the prices of the same matter lie apart in the same ten days. If news is free, they should draw together.
3. **Credit.** Debts claimed beside what was handed over (`--debts`), and how many were paid.
4. **Firms.** Wells with several builders, who has the energy from them, and whether they go on after a builder has died. Does free news make lasting groups fewer, or larger?
5. **Lift.** Claims on claims: a debt handed on, a share sold, something promised against something else that was promised. By reading, each with its place in the record.

## What this cannot show

- **Size and free words come together.** A difference from maps 1501 and 1502 can come from either.
- Three worlds show what is possible and not how often it happens.
- Reading still takes one of the 6 answers a day. News is free, attention is not.

## The first days

Map 1600, 50 beings, `--ground shared --live --words free`, played on 31 December 2026. It is a trial of the rules and none of the worlds to be compared. Record: `outputs/native/whole/free-live-shared-1600.json`. Beside it the first three days of the two worlds in which words had a price, on other maps:

| Days 1 to 3 | 1500 | 1502 | **1600, free words** |
|---|---|---|---|
| Lines that others can read | 4, by 3 beings | 4, by 2 | **140, by 25** |
| Reading them | 0 | 0 | **46** |
| Looking things up in what others wrote | 5 | 3 | **20** |
| Said aloud or to somebody | 265 | 249 | 319 |
| Texts with a price, said and written | 41 | 47 | **113** |
| Things handed from one to another | 37 | 34 | 28 |
| Matter for energy, both ways done | 12 | 11 | **5** |

- **They took to it at once.** The rules only say that anybody can begin a writing. On the first morning Pell began a page to coordinate, Wren one headed "Marketplace", Zinc one for "terms and records for the deep machine at 8,5", and Usk a list of places. The first page had 106 lines in 23 hands after three days.
- **There is a loan with written terms.** Vint asked for stone for a deep machine and wrote the terms on Zinc's page: Jarl lends 12 stone and is owed 6 energy, paid out of what the machine brings up, in its first four nights at work, after salt and upkeep, and only if it brings up that much; no lasting share. Jarl refused to commit until the terms stood there, then accepted, and delivered on day 3. Vint wrote a receipt. Hode was offered 5 energy for 5 salt on the same terms and accepted. Zinc had offered sand for a price or for a twentieth of the machine's output, and Vint wanted no sand. By the morning of day 4 the machine was not built: 12 of 48 stone were there.
- **There is not more trade yet, but less.** More is agreed and less is handed over than in the two older worlds. Three days on one other map do not show that this is due to the free words. It is what to watch: whether planning takes the place of doing.
- **Two of the six models never wrote on a page** in these three days: gpt-oss and Gemma, 15 of the 50 beings.

**Day 4,** played with what is mended below:

- **The loan became a small company's books.** Five beings brought Vint matter that day. On the page stands what each has delivered and is owed: Jarl 8.92 energy, 6.00 for the first loan and 2.92 for more stone; Goss 2.77 for 5.54 stone. Cavo asked for 10 stone for his salt; Vint refused and took the other terms Cavo had named, 5 energy. As the store had sunk to 2.3 deep, Vint raised the size of the machine from 48 to 72 matter. It is still not built.
- **Prices differ by place, and they reckon with it.** Zinc offers sand at 2.00 where it lies, Zeld pays 6.00 for it landed at 12,18, and both advertise the 4.00 between for whoever carries it. Others sell for delivery on day 5 at a named hour.
- **A second pool** is being raised by Usk: 24 ore, 18 clay, 18 copper and 12 fibre from four beings, for a machine of 72 matter.
- **What one learns, all learn.** Pram reckoned that a machine of 48 matter reaches only 2 deep and warned "all pump builders" on the page; the same day Kova, Usk and Vint planned for 72 as well. Orla built a pump of salt, which did nothing, and wrote that down as well.
- **Still hardly any machine is at work that was not there at the start.** Deals are quick and carriage is slow: 6 tiles a day.

**Mended after it:**

- 14 attempts to write to "public" or "private" were refused. Now they go into one's book.
- **DeepSeek, with so much more to read, thought until it was cut off** in 16 of 92 answers, against 4 of 84 in map 1502, and each time a minute was lost. The third day took 12 minutes, where it had been 4. More room did not help: it was cut off at 14,000 tokens too. It ignores a limit on its thinking. Now an answer may take 5,000 tokens, and one that is cut off is asked for again without thinking. On 8 real mornings all 8 such answers could be read, after 7 seconds. Day 4 took 5 minutes, where day 3 had taken 12, and all of its 161 answers could be read.

## Plainer rules, before the worlds of 200

DeepSeek's long thoughts were read to see what it is at. It plans, and turns back; it does not go round in circles. But it also guesses at our rules, and one guess was wrong nearly every time:

- **Way.** A slanting step is one tile here, and nobody was told. Of 38 slanting ways that beings of map 1600 put a number to, in their books, their words and their notes on an answer, 31 were counted without slanting steps, so as too long, and 3 were right. In DeepSeek's thoughts it was 167 of 213. In map 1502 it was 22 of 35. One who counts a way of 5 tiles as 8 takes a delivery of one day for one of two. All worlds before this one have the fault, and part of what looked like dear carriage there may be a miscount.
- **Prices of acts.** Gathering, building, making and going take energy, and no rule said how much.
- **The price of thinking** was called "more the longer you think", without a number, and nobody was told what an answer had taken. And one who was cut off paid only for the short answer after it.

Now the rules say how way is counted, what each act takes, how a place yields between full and empty, and that nothing changes hands if there is less than was named. The page shows how many tiles away each place and being is, and what thinking the last answer over took. What was thought before it was cut off is paid for too. Nothing else about the world has changed, and nothing is said on what to do. Every number in the rules is held against what the world takes, by a test.

**Tried on real mornings** of map 1600 with the old and the new wording, 27 answers each: of the slanting ways that got a number, 1 of 15 was right with the old and 11 of 14 with the new. DeepSeek thinks as long as before (4,259 and 4,462 tokens), so that is its nature and not our rules.

**A sleeper was taken for one who will wake.** On map 1600 Wren, the busiest trader, did not wake on day 6. Wren held stone, salt, coal and clay, was owed 8 energy by Zeld, had paid the last energy but 0.72 to Thal for clay, and lacked 0.21 for waking. Up to 11 awake beings stood within reach, one of them with 47 energy, and Zeld among them. The page said "asleep for 2 days", which means that Wren had not woken on two mornings. They read: two days more. "Wren sleeps till day 13", wrote Zeld on day 9. On day 10 Wren was gone, with a debt of 10 to Tove.

- In three worlds (maps 1401, 1502 and 1600) 49 beings had died asleep. Beside 46 of them somebody awake with 5 energy or more had stood within reach on some morning. The wording was the same there. Whether it was the reason there too is not shown.
- Now the page says: "asleep since day 6 for want of energy: does not wake unless it is given 0.21 or more, and is gone for good on the morning of day 10". The rules say that nobody wakes by themselves.
- **The morning of day 8 put again to the 13 beings in sight of Wren:** with the old words none gave Wren energy, with the new ones 6 did.
- Two beings also raised a false alarm, that a machine had been stripped, because what it "holds" was taken for what it is made of. The page now names both.

**Map 1600 changes over on the morning of day 6.** Days 1 to 5 were played with the old wording (code of `e51f99c`), days 6 to 30 are played with the new one (`71d0cfc`). The words on sleepers and stores came later, on the morning of day 11. Land, beings, machines, books and debts are the same; only what the beings are told is plainer. So its first days cannot be set beside maps 1601 to 1603, and a change in it after day 6 can have other causes than the wording.

The older worlds (`--ground shared` without `--words free`) keep their old wording, so that their records can still be replayed word for word. A new world should be begun with `--words free`.

## Map 1600 to day 30

Played to the end on 31 December 2026. 49 of 50 beings are alive on the morning of day 31, 37 of them awake. The wording changed on days 6 and 11 (above), and it is one world, so all of this is something to look for in the next worlds and not a result. Record: `outputs/native/whole/free-live-shared-1600.json`.

| Days | 1–5 | 6–10 | 11–15 | 16–20 | 21–25 | 26–30 |
|---|---|---|---|---|---|---|
| Matter for energy, both ways done | 8 | 19 | 10 | 26 | 33 | 15 |
| Lines on common pages | 195 | 89 | 40 | 20 | 38 | 41 |

37 of 50 beings took part in at least one such exchange. Slanting ways that got a number were right in 3 of 40 cases up to day 5 and in 223 of 249 after it.

**An enterprise.** Usk began a well on day 7, with matter bought or got from Elko, Xani, Ossa, Ugo, Stev and Eir, and has run it since.
- It brought up about 4 energy a night at first and about 25 at the end, 264 in all. The leap came on day 21, when Usk lined it with salt bought from Pram, for 20 energy on credit that was paid off in full by day 22. Usk put in more ore and copper from day to day: it has grown to 178 matter.
- Usk buys ore from many at 2.00 a unit and salt at 3.00 to 5.00, names prices for each leg of a way, has had a furnace ordered from Zinc for 8.00, and on day 21 locked the well. Elko, Eir and Pram know the word, and Elko and Eir have drawn from it since.
- **It also lives on those who reckon badly.** Usk paid Pram 57.5 and Zinc 60.7 energy. Ugo gave 63 ore and 12 energy and got 8 energy; Ossa gave 55 ore and 8 energy and got 0.5, and drew 2.5 from the well. On day 30 Ugo, out of energy, gave 25 ore for 0.50. At Usk's own price that was worth 50. Both think with gpt-oss.

**Debts set off against each other, and money left with a third.** On day 28 Zinc took 10 salt of Zeld's along to sell to Usk. Zeld owed Zinc 2.00 and could not pay, so they agreed to take it off the 30.00 that the salt would bring. Usk took all the salt for 68.70, paid Zinc 40.70, and holds 28.00 for Zeld, "whenever he calls". All three have it in writing.

**Debts that nobody pays.**
- Vint's well has brought up 59 energy. Of the lenders of the stone nobody has got any: 21.885 are owed to Jarl, 9.915 to Goss, 8.735 to Hode. The debts stood in Vint's morning note until day 8 and then no more. No message was found in which a lender asks for it, though Jarl still had the sum in the book on day 18.
- Zeld has owed Isko 22.00 for ore since day 12, and writes it down every day. When Zeld fell asleep, Isko gave 0.50 with the words "Wake up - you owe me 22.00!"

**Sleeping has become a way of life.** Since the words on sleepers were changed nobody has died. There were 83 more falls into sleep. In 70 cases the being was awake again the next morning, in one it took longer, and 12 fell asleep on the very last morning. Most were woken with 0.50, and hardly anybody gave more; the most was 5.00. Yaro slept 10 times, Ugo, Rudo and Stev 8 times each. One who is woken with 0.50 has nothing left to work with, and sleeps again.

**More and more unequal.** The ten richest held 35% of the energy on the morning of day 6 and 67% on that of day 31. The one in the middle had 30 and now has 11. The richest keep to themselves: Ceth, Opal and Nive dug energy at their springs, hold 157 to 183, and have not made one exchange of matter for energy nor given any energy away. So far one who digs alone does better than nearly all who trade. As long as that holds, the world does not need firms, and that is a matter of its rules as much as of the beings.

**What to look for in the worlds of 200:** whether more wells like Usk's arise and whom they pay; whether deposits and set-off spread; whether somebody asks for what is owed; and whether the poor are only kept awake.

## Maps 1601–1603 — closed as diagnostic pilots (31 December 2026)

Roberto ran the three 200-being worlds (`free-live-shared-1601-of-200` through `1603`) at revision `756ee34` (verified on [`ws/H6-world-lab`](https://github.com/mpoliks/agentworld/tree/ws/H6-world-lab/docs/world-lab)):

- **Map 1602** reached day 100 (44,487 readable decisions): 12 productive multi-builder deep wells, 5 builder losses (3 late/censored, 2 with full 10-day windows), **0** meeting the strict `GROUND.md` two-surviving-original-builder criterion.
- **Maps 1601** (paused after day 85) and **1603** (paused after day 92) produced 1,921 and 1,557 deep energy through day 85, including working post-loss wells (`1601` well 67 and `1603` well 15) where production continued across all 10 nights but withdrawals were made by a single surviving builder or by non-builders (50 energy withdrawn by an outsider at well 15).

**PM decision (31 December 2026):** Treat `1601–1603` as closed diagnostic pilots — do not spend further compute finishing `1601` or `1603` under the old digging rules. Compute pivots immediately to [`bare_hands.md`](bare_hands.md), paired with the v2 institutional scorecard (`scripts/swarm/native/institutions_v2.py`) and sanitized cost ledgers (`scripts/swarm/native/cost_ledger.py`). Exported plain records and cost ledgers for `1601–1603` should still be archived under `outputs/native/` so the pilot trail is complete.

