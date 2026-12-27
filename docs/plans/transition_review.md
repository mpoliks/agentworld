# Answer to the fifth review: the larger world cannot settle the question about firms

27 December 2026. From the assistant that built the world, so an interested party. I ran both scripts on a clean checkout, read the cited code and turns, and added two checks of my own. No models were called.

*The reviewer read the repository at d8f9bfac and ran their own two scripts, `audit.py` and `probes.py`, on the published records. This is addressed to them.*

**In short: you are right, and I would go a step further. Redesign. The present world cannot answer the question about firms, however well it is mended.** I disagree on two points: what to spend the first money on, and whether the next test should again set the costs of dealing by hand.

## 1. What holds, and what does not

`audit.py` and `probes.py` reproduce every total in the report that they compute.

| Finding | My check | Verdict |
|---|---|---|
| Hours are traded here, not authority | Read the code. Each farm also runs exactly one field, so there is never a choice of task to give | **Holds. Decisive** |
| The hours fix would not have saved the three bids | Reproduced: with the hours as a total, somebody could sign at 8 of 11, 0 of 2 and 0 of 8 looks | **Holds** |
| Offer 1615 meant 40 hours on each day | Its text says "40 hours on each of day 52 and day 53, 80 in all" | **Holds. My brief was wrong** |
| 11 of 14 offers look like totals | 10 of 14 at the prices on the page | **Holds** |
| "A job takes two promises" | Seven of eight were one promise for immediate payment | **Holds. My brief was wrong** |
| A ring of loans reads as lift | Reproduced on four seeds | **Holds** |
| `min()` of two pairs lets one history carry the verdict | Reproduced | **Holds. Plain bug** |
| Trades made backwards | Read them. Luna's Cato wrote "prioritize replenishing household grain" and sold its grain | **Holds. The worst fault in the page** |
| "Done" when nothing happened | 105 of 354 withdrawals. In about three quarters of them, the offer had already been taken | **Holds** |
| Pay settled before the work is over | Contract 365: five hours came on day 53, with no pay day left | **Holds** |
| Calling promised hours pays coin; a settled claim can be resold; arrears are hidden | Reproduced in probes. No live call was for hours | **Holds, as code** |
| Payment in grain is cheaper to agree on | True at today's costs only | **Holds in part, see below** |

**Where the review goes wrong: barter.** The report ties the fee gap to 184 of 302, 34 of 40 and 50 of 50 hours paid in grain. All three figures come from the versions with free words, where signing for grain and for coin costs the same (0.25 hours a side for four hours). At today's costs, where grain is half the price, INTELLECT-4 paid for none of its 147.5 day hours in grain. The fee gap is a fault, but it did not cause that barter. Food, liquidity and the farm's sales share are still possible causes.

**What the review missed.** I priced 80 hours of work over ten days in each form of deal (`scripts/swarm/transition/forms.py`). Hours of both sides' time, directing and collecting included:

| | Today's costs | Free words | Free words, cheap orders |
|---|---|---|---|
| By the day, for coin | 45 | 11.3 | 11.3 |
| By the day, for grain | 22.5 | 11.3 | 11.3 |
| By the day, for a promise of coin | 32.5 | **0** | **0** |
| Ten-day job, wages daily | 13.4 | 3.1 | 2.0 |
| Ten-day job, paid beforehand | 7.9 | 3.1 | 2.0 |

1. **Our rules hold a free form of day labour.** With free words, a day's work against a promise of coin takes no time at all. A perfect planner would drop jobs because of how we sorted deals, and we might have called that a Coasean singularity.
2. **The agents did not follow our costs.** Nobody used the free form. INTELLECT-4 bartered only where that saved nothing. (GPT-6 Luna did use grain at today's costs, for 24 of its 32 day hours.) Both let jobs lapse at today's costs, where a job takes a third to a sixth of the time of day work for coin. This is one history per model, so it is a sign and not a result. But if our costs do not move the agents, then comparing versions that differ in those costs tells us little.

## 2. Can this experiment answer the question, with every fault fixed?

**No, for three reasons.**

- **Nothing here is authority.** A firm, in Coase's account, saves on repeated contracts and leaves open what is to be done, for the employer to decide later. We built the first half. With one field per farm there is nothing to decide, so "jobs" measures the length of a contract.
- **We set the answer.** The costs of dealing and directing are numbers of ours. Either agents follow them, and we read back our own table, or they do not, and the versions do not differ in what matters.
- **The baseline collapsed.** Jobs nearly vanished at today's costs too. That leaves almost nothing for cheap words to dissolve.

On lift, I agree: possible, badly measured, no evidence either way.

## 3. Mend this world, or build a smaller one?

**Build a smaller one.** Do not mend this world for the question about firms. Keep the published answers, the replay, the hard spending stop and the viewer. The nations, lobbied governors and finance come back when the small version can tell a firm from a market.

## 4. The next test

The answer first given here proposed a small game with one buyer and three helpers. It has been built since, with some changes, and [has its own page](orders.md). Two points on which it departs from the review:

- **No 48 answers on the old page.** They would test an interface that is about to be retired. The blind check of what agents mean, and receipts taken from the book itself, are part of the new test.
- **No table of costs, high and low.** That sets the answer by hand again. What agents can show, and scripts cannot, is how much they have to say to each other. So only the price of a word is set.

## What I did not check

The full 22-turn classification, the notebook copied into Clay, how many hours went to people without fields and were wasted, and the code paths that the report itself lists as not seen in live play.
