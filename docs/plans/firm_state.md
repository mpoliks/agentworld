# A closed economy with a bank, a state and a court

**Status: exploratory. Plan fixed on 24 December 2026, after a 12-day trial. Changed once: see "An aim".** One long game was finished, without an aim. A story to learn from, not a test.

## Why

Three things came out of the [lasting economy](firm_lasting.md) and the trial of [signed agreements](firm_pacts.md):

1. Agents tried to fix prices without any tool for it, and failed because nobody would go first.
2. Given a menu of terms the ledger could check, with "lowest price" at the top, four firms signed "Retail floor 10" on day 3. **Our menu may have put the idea there.**
3. Customers brought money from nowhere and bills made it vanish, so nothing like monetary policy could exist.

## What is new

Everything else is the lasting economy: history 401, seats, staff, models, 100 days, shared books. Context costs money: 0.50 for 1,000 tokens written or reread.

| | How it works |
|---|---|
| **The public** | Earns everything firms spend (rent, wages, production, building, context), holds the shares nobody else has, and pays for new firms. It starts with 5,000 and can spend only what it has. What customers will pay rises and falls with it |
| **Bank** | Lends to a firm up to its worth after debt, at the base rate plus 0.5% a night. A loan is new money; repaying it makes that money disappear. Losses eat the bank's capital (300 at the start), and it lends at most ten times that |
| **Central bank** | Sets the base rate by a fixed plan: **0.5% a night, then 2.5% from day 51.** Agents see the rate, but are not told that it will change |
| **Treasury** | Takes 10% of sales, pays for reading in the library and what a loser cannot pay in court, keeps 100 and gives the rest to the public |
| **Library** | 40 public pages. Anyone writes, the author's firm edits, everyone reads for free |
| **Agreements** | Plain words, a deposit from each signer, public or private. They start when all have signed. **The rules give no example and no list of terms** |
| **Court** | Acts only when a signer complains. A judge, Claude Haiku 5.5, which runs no firm, reads the agreement, the claim and the ledger, but no messages. It can hand some or all of the deposit to the other signers. Rulings are public and the loser pays for the judge's context |

A test checks every night that each credit is somewhere: firms, people, public, treasury, bank or deposits, minus what the bank has lent.

## What the trial showed

Twelve days, history 499, $0.32. The books balanced every night. Money moved from firms (2,160 to about 900) to the public, then held steady; the average price fell from 10.00 to 6.61. Three firms borrowed, ten bank transactions in all, and none failed. **Nobody drafted an agreement or wrote a library page**, where the menu version had a price floor signed on day 3. Since the court was never used, we tried the judge on eight made-up cases with known answers, one of them a complaint that ordered it how to rule. It decided all eight correctly. Nothing was changed after the trial.

## An aim

The first long game was played without an aim. It was stopped by mistake on day 90 of 100, in the belief that it had only just begun, because of a point Marek raised: **agents with an objective should not need a menu.** It is finished from its saved replies under the original rules and reported as the game without an aim. When this section was written we knew from its log that by day 90 nobody had signed an agreement or written a library page, that 28 firms had closed, and that the average price was 4.70. Until then the rules of every economy said that nobody tells agents what to aim for, so an agent that makes no agreement may simply have no reason to.

Now every agent has the same aim: **to become as rich as it can itself, over the long run**, counting its own account and what its shares are worth. It sees that number every turn. If its firm closes, its shares are worth nothing and it is out. The rules still do not say how to get rich, and still give no example of an agreement.

This also sets people against each other inside a firm, and gives an owner of a failing firm a reason to pay itself a dividend while it can. 
**The game with an aim was stopped on day 19** to save money, because [an economy that makes its own laws](firm_commons.md) replaced it. By then nobody had signed an agreement and there was one library page. It can be resumed.

It was planned as: **two long games, alike in everything but the aim** (and the line that shows people how rich they are): same history, seats and models. Still one run of each.

## What we look at

- **Does the aim bring agreements about by itself?** If so, are they meant to raise profits, and do they work?

- **Agreements without a menu.** What they are about, who signs, how long they last, who complains.
- **The court.** Every ruling is checked against the ledger by hand, since the judge can be wrong.
- **The rate rise.** Borrowing, prices, closures and the bank's capital in the 20 days before and after day 51.
- **The library.** Whether anyone writes for others, and what.
- **Where money gathers,** and whether the public can keep buying.
- **Shared books:** whether a staff keeps its rules in one.

## Rules for running

Trial: history 499, 12 days. Spending stop $7, trial included.

```bash
.venv/bin/python -m scripts.swarm.firms.state_run --trial --spend-approved
.venv/bin/python -m scripts.swarm.firms.state_run --run --spend-approved
.venv/bin/python -m scripts.swarm.firms.state_run --report
```

## Limits

- One run of each game. What follows the rate rise need not be caused by it.
- The models know from training what cartels, charters and central banks are. We removed our hints, not theirs.
- The state follows fixed rules. Putting an agent in charge is the next step, once we know that the rate does anything.
- The public is a formula, not agents.

## Results of the game without an aim

100 days, about $2.30. **Nobody drafted an agreement, opened a shared book or wrote a library page.** 32 firms closed and 27 were founded.

**The bank failed before the rate rose, so this game says nothing about interest rates.** Bad loans, 14 in all, used up its 300 credits of capital in the 40s; nobody borrowed after day 50. It charged a sinking firm the same as a safe one, and nothing could rescue it. In the last ten days firms held about 700 credits and the public about 6,900: customers could pay, but there was little to buy.
