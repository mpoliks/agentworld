# Words are free, and the worlds are larger

Written on 31 December 2026, before any model has lived in such a world. Code: `scripts/swarm/native/free_words.py`. Tests: `engine/tests/test_native_free_words.py`.

## Why

Marek: information is not cheap enough, neither to log nor to work with on message boards. The record of map 1502 bears this out. In 41 days fifty beings wrote 4,606 entries in their books, looked something up 90 times, wrote 39 times on something others could read, and read such a thing 26 times. Our rules were the reason:

| | Until now |
|---|---|
| A text of 1,200 characters on a tablet | 0.60 energy, and once more as "thinking" by its length. A day awake is 0.50 |
| Keeping a note | 0.10 a day for each 400 characters. One being died beside a furnace that had made enough for both of them, short by exactly this |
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
