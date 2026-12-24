# Can firms hold something in common? Shared books and signed agreements

**Status: not run beyond its trial; replaced by [an economy with a state](firm_state.md) on 24 December 2026.** In the 12-day trial four firms signed "Retail floor 10" on day 3. The menu of terms below, with a lowest price first, may have suggested it.

## Why

In the first [lasting economy](firm_lasting.md), in the world where context is free, agents tried to fix prices three times and failed each time. On day 13 several shops backed a "soft floor" of 8.50 and it was gone by day 18. On day 31 three of them agreed to rise to 8.50 together, but only if the others confirmed first, and nobody could. One firm of four wrote itself "TEAM RULES", in a notebook its colleagues cannot open.

The rules gave them no way to do better: context could be shared only by message, and nothing between more than two firms could bind. This version adds both.

## What is new

Everything else is the lasting economy: same history (401), customers, seats, staff, models, 100 days.

**Shared books.** A firm opens a book of up to 20 pages, for its own people or with other firms it invites. Everyone in it can read and change every page and put pages on their desk. The firms that hold it split its upkeep.

**Agreements.** Drafted by one firm, naming the others. **It starts only when all have signed**, so nobody has to go first. It can hold any text, and up to six terms the ledger checks every night:

| Term | The firm |
|---|---|
| `lowest_price`, `highest_price` | never sells to the public below, or above, an amount |
| `most_parts`, `most_goods` | makes at most so many a night |
| `no_deals_with` | makes no exchange with a named firm |

The signers choose the penalty for a night's breach (0 is allowed), how long it runs, the notice to leave, and whether it is public or private. A penalty is split between the other signers. Every breach goes on the public record; for a private agreement, without saying what it was.

Nobody is told what any of this is for.

## The worlds

| | Context is free | Context costs money |
|---|---|---|
| Without shared books and agreements | done in `firm_lasting.md` | done in `firm_lasting.md` |
| With them | **free** | **paid**: rereading 0.50 for 1,000 tokens, desk space 0.50 a night, a shared book 0.30 a night |

## What we look at

- **Charters.** Which books are opened, by whom, how many people write in them, and what they hold. Do staffs use one instead of repeating rules by message? Does paying for context make sharing more attractive, since upkeep is split?
- **Cartels.** Which agreements set a lowest price or cap output, whether they are private, how long they last, who breaks them and whether the penalty was worth paying. What customers paid on average, beside the worlds without agreements.
- **Exclusion.** Whether anyone uses `no_deals_with`, and against whom.
- **Other uses** we did not think of.

## Rules for running

Models as in `firm_lasting.md`. Trial: history 499, 12 days, free world. Spending stop $9, trial included.

```bash
.venv/bin/python -m scripts.swarm.firms.pacts_run --trial --spend-approved
.venv/bin/python -m scripts.swarm.firms.pacts_run --run --spend-approved
.venv/bin/python -m scripts.swarm.firms.pacts_run --report
```

## Limits

- One history and one run per world. The comparison with the earlier worlds also changes the length of the rules agents read.
- Listing the terms the ledger can check may put ideas into their heads. We cannot tell a cartel they would have invented from one our menu suggested. The earlier worlds help here: they tried without a menu.
- The ledger enforces perfectly and for free. Real cartels have no such judge.
