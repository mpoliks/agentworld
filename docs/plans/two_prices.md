# Two prices: does talk get cheap inside the firm, or in the market?

**Set aside on 27 December 2026. No model has played it.** [A review from outside](orders.md#what-the-third-review-changed) found two faults in its main comparison, and we found the same when we worked it out again:

- **"Easier market" is really a tax on firms.** Talk with one's own helper costs twice as much there as talk with a stranger. At the same price for both, keeping one on would be ahead, and there would be nothing to compare.
- **The pay of the first deal differs between the two worlds, too:** 17.3 and 14.4. With 14.4 in both, neither way is clearly ahead in one of them. So agents could bring about the whole effect without a thought for the price of a word.

[Orders or offers](orders.md) is played first. The question here is still open. It needs a game in which people who work together can do what one cannot, and not only a second price. Below is the plan as it was. Its code is in commit `7a39f09`, and no longer in the repository as it is now.

---

*Designed on 27 December 2026, before any model has played it. It builds on [Orders or offers](orders.md), whose game it uses. If a reviewer from outside agrees, it is played in place of the study planned there: it takes no more games, and two of its four worlds are the ones that study would have used for firms that are there from the start.*

## The question

Agents may make talking cheap. That can happen in two places, and they pull in opposite directions.

- **Between strangers.** If finding, asking and settling with anybody costs next to nothing, there is little reason to keep people on. That is the ["Coasean singularity"](https://www.nber.org/papers/w34468) that Shahidi and others ask about.
- **Between people who work together.** If those inside a firm understand each other almost for free, a firm can do more. [Imas, Koh and Legg](https://arxiv.org/abs/2611.05417) show in theory that this can lift the ceiling on how large firms get.

In the study that was planned before, one price covered all talk. So it could not tell the two apart. **This one gives each a price of its own.**

## What varies

The game, its histories, its page and its rules are those of [Orders or offers](orders.md). Quill has customers, and three helpers can do the work. All games begin with one helper on hand, for whatever comes. Only what a word costs is different, and the page says both prices in the same sentence in every world:

> Between Quill and somebody whose deal for places holds in this round and was made in an earlier one, a word costs … coin. Between any others it costs … coin.

| World | A word to others | A word between those who work together | Best way, by rule | Ahead of the next best by, a round |
|---|---|---|---|---|
| **Today** | 0.06 | 0.06 | keep one on | 3.2 coin |
| **Easier market** | 0.03 | 0.06 | job by job | 2.6 |
| **Cheap inside too** | 0.03 | 0.0006 | keep one on | 3.4 |
| **All cheap** | 0.0006 | 0.0006 | job by job | 4.4 |

(Players by rule, 200 games each, each way at its best as tried out in other games.)

**Why half price, and not a hundredth, in the two worlds between.** With talk to others as dear as today, keeping somebody on pays whatever talk inside costs. With talk to others almost free, buying job by job does. In both cases the price inside changes by how much, and not which. It decides only in between:

| A word inside costs | Keeping somebody on pays until a word to others costs less than about |
|---|---|
| 0.06 | 0.041 |
| 0.03 | 0.028 |
| 0.015 | 0.016 |
| 0.0006 | 0.015 |

So in this game it is a race: as talk with others gets cheaper, firms last only as long as talk inside gets cheaper too, and down to a quarter of today's price outside.

**Who counts as working together.** Only somebody whose deal for places was made in an earlier round. A deal for one named job is dealing with a stranger, and so is the first round of any deal. Without that rule there is a way round the price: take somebody on for a single place and a single round, and give the order at the inside price. With it that is worse than buying job by job in all four worlds. Nobody can hold two deals for the same round, so a small standing deal cannot serve as a pass to cheap talk either.

**The first deal's pay follows the same rule as before:** its helper is one coin a round better off than elsewhere, on average. Handing in is said inside, so that makes 17.3 coin where talk inside is dear, and 14.4 where it is cheap.

## What it would mean

What is measured is the share, as before: how much of the paid work of rounds 5 to 8 was done by somebody who had been kept on, on a job that Quill chose in that round. The page does not say "firm", "market" or "inside".

**Each idea of what decides leaves a mark of its own:**

| If this is what decides | Today | Easier market | Cheap inside too | All cheap |
|---|---|---|---|---|
| **The race between the two:** agents do what pays here | high | low | high | low |
| **The market:** any easier dealing with others ends firms | high | low | low | low |
| **The inside:** firms last wherever they talk cheaply | high | low | high | high |
| **Habit:** firms last because they are there | high | high | high | high |
| **The handover:** agents end them at once, whatever talk costs | low | low | low | low |

**Three questions to each model,** each a comparison of two worlds in the same twelve histories:

1. *The main one.* Where dealing with others is easier, does cheap talk inside keep firms alive? (cheap inside too, against easier market)
2. Does easier dealing with others end firms, if talk inside stays dear? (today, against easier market)
3. Do firms end when all talk is cheap? (today, against all cheap)

A share "goes" if it was at least a half, falls to half of that or less, and by at least 0.15, and luck alone would do that in no more than 1.7% of cases (5% shared among three questions; exact sign-flip test). The other answers are fewer, last, none to begin with, more, and *cannot tell*, by the limits in [the first plan](orders.md#what-it-would-mean). Too little finished work, or too many games without a share, and nothing is read. Each model answers by itself, and something is said of both only if both say the same.

**Tried on players whose ways we know,** 20 times 12 histories each: all of the ideas above are told apart, without one mistake. Players who toss a coin get "cannot tell" in 97% of cases or more on each question. Players who do what pays in three games of four, and toss a coin in the rest, are recognised in about 91%. If they do so in only half of their games, that falls to 41 to 47%, so **"cannot tell" will not mean that nothing is there.**

Beside the share we show, for each world, how many helpers work for Quill, what Quill and the helpers are left with, what is spent on words, and how many words go to others.

## Who plays, and what comes first

INTELLECT-4 and Mistral 5 Flash, histories 101 to 112, four worlds: 96 games.

1. **The two blind readings of [the first plan](orders.md#what-the-fourth-pilot-showed)** have to pass, by somebody who did not build this. They ask whether agents do what they mean to do, with these acts and this form.
2. **A pilot of eight games** follows, history 113 for INTELLECT-4 and 114 for Mistral, all four worlds. It has to pass the limits that a program can check: 70% of the thriftiest player's worth in rounds 5 to 8, 50% in the whole game, and no more than 5% of answers that cannot be read. Shares are not looked at.
3. It needs no third blind reading, since only the sentence about prices is new. All games of the pilot are put here in the open instead, so that anybody can check whether agents take the right price for the right person.
4. Then the 96 games. The program refuses to start them before 1 and 2 are done.

## What it cannot show

- **Not where the world will go.** We chose prices at which the best way turns. The test is whether agents follow, and which idea describes them, not whether real talk will be cheaper inside or outside.
- **Not that firms grow.** No job here is better done by two, so one helper is all that pays: keeping all three leaves Quill much worse off than keeping one. The large firms of Imas, Koh and Legg cannot appear.
- **Not how coordination gets cheap.** In their theory it is a skill of the agents. Here it is a price that we set.
- **It leans on the 25 words that every message counts.** With 15 instead, the leads in "today" and "cheap inside too" shrink to 1.5 and 1.3 coin, and with 10 to almost nothing. With 35 words, or with players who add 15 needless ones, the best way is the same in all four worlds.
- **Part of the main comparison runs through the first deal's pay.** If that were 14.4 coin in every world, the two ways would be even in "easier market". If it were 17.3 in every world, the lead in "cheap inside too" would be 0.8. We think the rule is right, since a helper who pays for dear words needs more to be as well off, but it is a choice.
- **Not lift.** New layers of finance get a test of their own.

## What would come next

**A game in which a team can do what one cannot:** jobs that take several helpers at once, so that a firm has something to grow for. Then the price inside could change how large firms are, and not only whether they are there. Two things from the paper belong there: teams of copies of one model against teams of different ones, since copies share their blind spots; and how much more a team gets done as it grows, with the same thinking for each. The authors ask for that last number, and early figures that they cite say that it grows more slowly than the team.

## How to run it

```
python -m scripts.swarm.orders.race                          # what pays, and does the reading hold? 45 seconds, no key
python -m pytest engine/tests/test_orders.py engine/tests/test_orders_race.py
python -m scripts.swarm.orders.live --stage race_pilot --dry  # how many answers; asks nobody
```

Code (in commit `7a39f09`): `race.py` holds the questions and the reading. The second price is in [`game.py`](../../scripts/swarm/orders/game.py) (`close`, `rate`, `message`), and the sentence in [`page.py`](../../scripts/swarm/orders/page.py). With one price, everything is as it was: the finished pilot games play back look by look.
