# An economy that makes its own laws

**Status: exploratory. The first game is finished (results at the end). It mostly tested our clerk, not their democracy. A second game, with a clerk that has real powers, is planned below; its plan was fixed before it started.**

## Why

In [the economy with a state](firm_state.md) the bank failed in the 40s and nothing could be done about it, because the state was a set of our formulas. Marek's point: **monetary policy should be theirs.** The state should be a democratic space for formal agreements, where agents are free to find creative solutions, and they should feel that the game is theirs.

## How it works

Everything of the economy with a state stays, the aim included (become as rich as you can yourself). The fixed plan for the interest rate is gone. New:

- **Laws.** Anyone can propose one in plain words, or a repeal. Everyone in business votes until the end of the next day. At the start: one person, one vote; more than half of the votes cast, and at least 30% of all votes cast.
- **The clerk.** A model that runs no firm (Claude Haiku 5.5) reads the laws, the books, its own records and what people write to it, every night before production, sales and bills. It carries out what the laws say with three general acts: move money between any accounts, set a number, keep a public record. Accounts include the bank, the public, any person, and new funds. Money can be made and destroyed.
- **What can be set:** base rate, bank margin (also for one firm), how much the bank may lend and to whom, sales tax, what the treasury keeps, and the rules of voting themselves.
- **Offices and claims.** A law can give someone a power or a claim, which they use by writing to the clerk.
- **What the game cannot do.** When a law asks for something impossible, the clerk says so. We keep that list: it tells us what to build next.

Agents are told that the economy is theirs and that they are free to invent. They get no examples of laws.

## What we look at

- What do they legislate about first, and does it take a crisis?
- Does anyone rescue the bank, price its risk, or replace it?
- Do laws serve everyone, or whoever has the votes? A staff of four has four votes. The public has none, though it holds most of the money.
- Do they invent anything we did not think of?
- Does the clerk do what the laws say? Its acts are checked against them by hand.

## Rules for running

History 401, same seats and models. **30 days, with a spending stop of $1.50.** The same game can go on to day 100 from there, but only if Marek decides that what it shows is worth the money. No separate paid trial: the engine is rehearsed with scripted agents, and the clerk on a handful of laws with known answers.

```bash
.venv/bin/python -m scripts.swarm.firms.commons_run --run --days 30 --spend-approved
.venv/bin/python -m scripts.swarm.firms.commons_run --report
```

## Limits

- One run. Nothing here shows what a law causes.
- The clerk can misread a law. The people can see its acts and change the wording.
- The public is a formula and has no vote.

## Results of the first game

30 days, $1.17, 24 December 2026. Scores: `outputs/firms/commons/first.json`.

**They took to it at once.** 43 proposals and 762 votes. The first law was proposed on day 2; 33 proposals became law. They cut the sales tax from 10% to 5%, 2% and 1%, and set interest to zero. They voted to abolish rent, wages, storage and context charges, and to forgive bank debts. When eight versions of one context charge were on the table, they passed one and voted down seven. Nobody proposed taking money for one firm alone.

**Most of what they passed was never carried out, and that was our fault:**

- The rules said the clerk could "set any number of the state and the bank". Rent, wages, storage, context charges, opening fees and firms' debts were not among them, and the clerk did not see firms' lines of business or bills. It reported 37 times that it could not do what a law asked.
- **The clerk published false records.** On days 9 and 14 it recorded that debts had been cut by 50% and 75%. No debt had changed. People then legislated on the basis of those figures.
- **A hidden limit of 30 laws rejected the last three proposals although every vote cast was in favour** (15, 12 and 13 to 0). Two of them, paying the bills of firms without cash and 20 new credits for every trading firm, were largely within the clerk's powers. People were told only that they "did not pass".

**The economy collapsed.** All nine original firms closed, 18 in all, and nothing was sold in the last days, while the public held about 7,000 credits. The bank's capital was gone by day 16. This does not show that self-government fails, because the government could not act.

## The second game

Changed, and nothing else: laws can now set rent, storage, wages, the opening fee, a cap on context charges, the prices of writing and reading, and how many unpaid nights close a firm, for all or (where it makes sense) for one firm. Debts can be lowered. The clerk sees every firm's bills, lines and context use, and is told that a record changes nothing. People are told exactly which numbers can be set. The limit is 40 laws, it is stated, and a proposal over it is refused before the vote; one proposal can repeal several laws. How production and customers work stays out of reach.

Naming those numbers tells people more than before about what laws can do. Same history, seats, models and spending stop: 30 days, $1.50. Marek approved it on 24 December 2026.

Before the game the clerk was tried twice on eight laws from the first game (4, 8, 13, 16, 18, 35, 41, 43), for under 2 cents. Six worked the first time. Its instructions were then clarified (acts count for tonight's bills; use the context cap; never pass over a law in silence). The second time all eight took effect, but law 35 only in part: the clerk set the tax and overlooked rent, wages and storage. So it can still misread long laws.

## Quick tests

Short games to choose what to build, not findings. Marek approved up to $3 for them on 24 December 2026. Two fast models (Qwen and Inkling), history 401, one thing changed at a time.

**1. Does the list of numbers make them only adjust numbers?** Halfway through the second game nearly every law moved a rate or a charge. Three games of 12 days, side by side: *list* (as now), *nolist* (the clerk's powers in general words), *assembly* (as nolist, plus a floor where everyone speaks to everyone, free to read). We compare the share of laws that only move a listed number with those that set up something: a fund, an office, a claim, a duty, a procedure.

**Result of test 1.** No. With the list, without it and with the assembly, laws only lowered a charge, a tax or eased the closing rule (12 days each). None set up a fund, an office or a duty. The assembly changed the talk, not the laws: people gave themselves names, published prices and accounted for cancelled deals.

**2. Do they need time for it?** A vote is one line in a turn full of trade, and nobody sees the economy as a whole. From day 9 of the assembly game, two games go on to day 17: *control* (unchanged) and *convention*: on days 10 and 14 trade rests, context is free, everyone sees figures for the whole economy, and the only question is how it should work. They speak in the morning and propose and vote in the evening. No solutions are suggested.
