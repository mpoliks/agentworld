# Orders or offers: a small test of when agents need a firm

*Built on 27 December 2026. The pilot has been played, the study has not. Rules for reading have changed since they were first written: one after [the pilot](#what-the-pilot-showed), and four after [an audit by Roberto Alonso Trillo](#what-robertos-audit-changed). Both sections say what was known at the time.*

**The question.** When talking costs agents almost nothing, do they stop keeping somebody on who does what is asked, and buy each piece of work by itself? That is the first half of [the question behind the larger world](transition.md). The second half, new layers of finance, gets a test of its own later.

**Why a new and smaller test.** [A review from outside](transition_review.md) found that the larger world cannot answer this, however well it is mended. Its jobs were only long contracts: each farm had one field, so there was never anything to tell anybody. What dealing costs was a table of ours. And jobs vanished at today's costs too, so there was nothing left for cheap words to dissolve.

## The game

One buyer, Quill, has customers. Three helpers, Moss, Reed and Fern, can do the work. There are six rounds.

- **News.** In each round customers want three jobs, one in the loft, one in the yard and one in the cellar. Usually one pays well, and which one is new each time.
- **They have to talk.** Only Quill sees what is wanted and what it pays. Only the helpers see what is stored. A job is a real one, though small: "the three heaviest crates that are not green, heaviest first". The list is right or it is not.
- **Helpers have something to lose.** Work costs them effort, more in one place than in another. Without a deal they earn something elsewhere, and how much changes with the round. Only they know both.
- **A deal says two separate things:** for which rounds it holds, and what the work is. The work is either one job, named in the deal, or places, and then Quill says in each round which job there. So agents can buy one job, take somebody on, or do anything in between. The page has no word for either, and says nothing about what would be wise.
- **Only the price of a word is set.** Whoever speaks pays for the time of everybody who listens. Every message counts as 25 words and those that are added to it, whatever it is about: an offer, an order, a yes. How much has to be said is up to them, and that is what we measure.

Quill always pays and helpers always work, so nobody can make a deal the wrong way round. A purse may go below zero, so no offer is hidden because somebody is short. An offer that cannot be taken says why.

## What varies

| | Words are dear: 0.06 coin each | Words are cheap: a hundredth of that |
|---|---|---|
| **It begins with a helper on hand,** for any job, until one of the two ends it | the world as it is | agents take over |
| **It begins with nobody** | | |

A coin is about a minute of a person's work, so a dear word is some three and a half seconds of a person's time. The news, the stores and the helpers are the same in all four.

**Which way pays turns with the price of a word.** Players by rule, 200 games each, coin that a round leaves for Quill:

| Price of a word | Keeps one helper, and says which job | Offers each job to all three |
|---|---|---|
| 0.0006 (cheap) | 11.5 | **15.6** |
| 0.02 | 10.1 | **11.6** |
| 0.03 | 9.4 | **9.6** |
| 0.04 | **8.7** | 7.6 |
| 0.06 (dear) | **7.2** | 3.7 |

At the dear price a third way, offering jobs to one helper after the other, is the best way without a firm. Keeping a helper still leaves at least a tenth more than that. **These numbers of ours make a difference possible.** Whether agents see it, and what they do about it, is the test.

**It rests on the 25 words that every message counts, too.** With dear words and fewer than about 12 of them, Quill does better by offering each job to all three. All four together still do better if Quill keeps somebody on:

| Words that each message counts, at 0.06 | Quill, keeping one helper | Quill, offering to all | All four, keeping one | All four, offering to all |
|---|---|---|---|---|
| 10 | 9.0 | **9.5** | **29.9** | 27.3 |
| 12 | 8.8 | 8.7 | **29.4** | 26.3 |
| 15 | **8.4** | 7.6 | **28.7** | 24.7 |
| 25 (what we play) | **7.2** | 3.7 | **26.3** | 19.4 |

## What is counted

**The share under orders:** of all the work that customers paid for in rounds 4 to 6, by worth, how much was a job that **Quill chose from two or more, under a deal made in an earlier round**. How long a deal lasts does not count. Somebody who is taken on anew each round, for whatever comes, is under orders too. Somebody who is kept on for the loft alone is not: there is one job a round in the loft, so Quill has nothing to choose.

A game in which nothing was finished in those rounds has no share. If that happens in more than 2 of 12 histories, the study cannot be read. If it happens at all, we say whether the answer would change.

Beside it, for each model and version:

- the share as it was first scored, which also counts deals that leave one job only;
- the share chosen from several jobs under a deal made in that same round, and the share of jobs named in the deal;
- worth of the finished work, words for each finished job, wrong lists, and pay for rounds in which nothing was asked;
- what each helper is left with, how many offers it made, how many were taken, and what it lost on the others.

## What it would mean

Two models, INTELLECT-4 and GPT-6 Luna, play six histories each in all four versions: 48 games. No history is played by both, so there are twelve that do not depend on each other. Read together, in this order:

| Reading | Rule |
|---|---|
| **Cannot be read** | In some version less gets done in rounds 4 to 6 than 70% of what the thriftiest player by rule finishes in them |
| **The handover itself breaks firms** | With a helper on hand and dear words, the share is 25% or less. Then the cost of talking is not the cause |
| **Cheap words dissolve firms** | With a helper on hand, the share is at least half with dear words, and at least 25 points lower with cheap ones. Luck alone would bring that about less than once in 20 times. If more than a tenth less gets done, that is said as well |
| **Agents keep what they are given** | How it begins moves the share by 25 points or more, and the price of a word by less than 10, both with a helper on hand and with nobody |
| **Firms outlive cheap words** | With a helper on hand the share is 75% or more at both prices, and they differ by less than 10 points |
| **Cannot be read** | Anything else |

The four shares and each difference between them are always shown, for both models together and for each by itself, whatever the reading says.

## What was checked for nothing

`python -m scripts.swarm.orders.reading` and `engine/tests/test_orders.py` (125 tests):

- **The reading knows players whose ways we know.** Eight kinds, 20 sets of 12 pairs each, and no mistake: those who do what pays, always give orders, take somebody on for one round at a time, always offer each job to all, or to one, keep a helper on for each place, go on as it began, or do nothing.
- **It seldom sees what is not there.** Of players who toss a coin in each game it says that cheap words dissolve firms in 1.5% of cases, and that the handover breaks them in 9.5%. It finds the effect in 97% of cases if players do what pays in three games of four and toss a coin in the fourth, and in 64% if they do so in every other game.
- **What is said is what moved.** In 40 games of random acts, everybody was told to the hundredth of a coin what an act cost them. No refused act changed anything. All coin is accounted for.
- **The same deal costs the same,** in a hundred ways of writing it, and no kind of deal is dearer to talk about than another.
- **Every kind of deal can be made, kept and paid,** offered from either side, at both prices.
- **The versions differ in nothing else** than the price of a word and the first deal, word for word.

## A pilot first

One model, two histories that are not used again, all four versions: 8 games. It stops there if:

- less gets done than 70% of what the player by rule finishes;
- more than 5% of the answers cannot be read; or
- in more than 2 of 40 deals an agent did something other than it meant. Somebody reads its thoughts and its page, with the price of a word taken out, and writes down what it means to do before seeing what it did.

What the pilot says about firms is not read, and the program no longer shows it. If it shows a fault, the fault is mended and this page says so. The study does not start until the pilot has passed.

## What the pilot showed

INTELLECT-4 played the 8 games on 27 December: 273 answers, all of them readable. [The records](../../outputs/orders/pilot) hold every page, thought, act and message.

| Check | Limit | Came to |
|---|---|---|
| Worth of finished work, beside the thriftiest player by rule | at least 70% | 93% |
| Answers that could not be read | at most 5% | none of 273 |
| Deals in which an agent did something other than it meant | at most 2 of 40 | none of 40 |

It passes. Of 284 acts 6 were refused, each with its reason. Three things to know about the blind reading:

- One thought (number 9) did not say from which round its offer should hold, so nothing there could be compared.
- Four thoughts named the price of a word, so in those the version was not hidden.
- The reader was the assistant that built the game, not somebody from outside.

**One rule is changed.** Output was to be judged over all six rounds. Games that begin with nobody lose rounds 1 to 3 to bargaining, and finish 43% (dear words) and 68% (cheap) of what players by rule do. In rounds 4 to 6 every version finishes as much as they do, or more. Bargaining is part of what is studied, and should not make a game unreadable. So output is now judged in the same rounds as the share under orders, and the early rounds are told beside it. Whoever changed this rule had seen the pilot's shares.

**Models talk more than players by rule,** 354 to 664 words for each finished job, not 123 to 325. So the table of what pays above holds for thrifty talkers. Keeping somebody on, or not, now rests on what agents really say.

The shares under orders are in the records. Two histories for each version say nothing about firms, and they are not read.

## What Roberto's audit changed

[The audit](https://github.com/mpoliks/agentworld/blob/9faa7ec/docs/plans/h6_orders_findings.md) was posted before the pilot was played, with the advice to settle these points first. We saw it only afterwards. Its numbers were reproduced to the last digit.

| What it found | What is done |
|---|---|
| **The score counted the wrong thing.** A deal made ahead for the loft alone came to 100% under orders, though Quill had nothing to choose | Only a choice from two or more jobs counts. The first score is shown beside it |
| **Six histories were counted as twelve,** because both models played the same ones. If they always did the same, luck alone could look like a finding in 11% of cases, not in 5% | Each model has six of its own. The number of games stays the same |
| **Opposite effects could cancel,** and be read as no effect | Each has to be small by itself, and all are shown |
| **No finished work was scored as 0%** | Such a game has no share, and is counted as missing |
| **What pays depends on the 25 words** | It does. The table above shows from where on |
| **The blind sheet** drew acts, not deals. It could hold an act that was never carried out, and let the price of a word through | Acts that were not carried out are left out, and prices are hidden in thoughts too. A new sheet holds all 27 deals of the pilot, each from both sides |
| **Helpers by rule forgot** what it costs them to say yes, and lost by one-round deals | They count it now. No reading and no number in the table of what pays changed |

**The new score was not picked to suit the results.** It is the one the audit asked for before there were any. But whoever put it in had seen the pilot under both, and the difference is large: in one game 85% by the first score is 8% by the new one. The limits for each reading stay where they were.

**A buyer by rule who keeps a helper on for each place** shows what the first score would have done. It was read as "firms outlive cheap words" and is now read as having none.

**Still open:** a reader from outside. [The new sheet](../../outputs/orders/pilot/for_a_reader.json) has 54 pages and thoughts, without what was done. Some thoughts still say that words are cheap or dear, and a page can show that a deal held from the beginning.

## What this cannot show

One buyer and three helpers are not an economy, six rounds are not a working life, and no helper can go to another buyer. The dear version is not people: it is the same models, for whom talking is made as dear as it is for people. The size of a message and the worth of a job are ours. So this can say whether the mechanism works in these models, and how much they need to say to each other. It cannot say what will happen to firms.
