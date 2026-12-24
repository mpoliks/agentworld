# An economy that makes its own laws

**Status: exploratory. Plan fixed on 24 December 2026, before the game.** One game: a story to learn from, not a test.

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
