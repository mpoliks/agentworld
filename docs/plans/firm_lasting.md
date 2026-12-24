# An economy that lasts, where remembering costs money

**Status: exploratory, finished on 24 December 2026. Results at the end.** Plan fixed after two trial games and before the two long ones. Two long games are a story to learn from, not a test. Nothing here can show that one thing causes another on its own.

## Why

In every game so far, agents lived 15 to 25 days, woke up fresh each turn and carried one note of 1,500 characters. In the [staff test](firm_teams.md) one person on a staff got about nine turns. That is too short to learn a trade, build trust or learn to work together.

Marek's question: **if agents live long, does context become a scarce good, as thinking did?** By context we mean what an agent has in front of it: its notes and old messages, which have to be read again every turn.

## The world

`lasting.py`, on top of the economy of `costly.py`. Nine firms at the start: three parts plants, three workshops, three storefronts. In each kind, one firm is run by four agents and two by one.

| New | How it works |
|---|---|
| Long life | 100 days, two turns a day (three for firms that pay for it), the same agents throughout. Nobody is told when it ends |
| Notebook | Up to 60 named pages of 4,000 characters each. The agent chooses which pages lie open on its desk every turn (4,000 characters, more if the firm rents space) and how many old messages it sees again. Of other pages it sees only the names |
| Capacity for sale | A firm can rent up to five more desk spaces of 4,000 characters for each of its people, and a third turn a day at noon (1.50 a night). It can start and stop any night |
| Steps | Up to three in a turn: look up a page, old messages, past deals, a firm's record or old prices, then act |
| One purse | No token grants and no debts. The firm pays cash every night for what its people wrote (0.50 for 1,000 tokens) and, in one world, for what they reread |
| Four without fixed jobs | A staff may divide the work as it likes, so we can see whether it does |
| Loans | Between firms, repaid every night by the ledger. What is not repaid is lost |
| Public record | Every failed delivery and repayment, for anyone to look up |
| New firms | Three days after a firm closes, investors open another of the same kind with new people |

## The two worlds

Same history, customers, models and seats. Only the price of context differs:

- **free:** rereading and extra desk space cost nothing.
- **paid:** rereading costs 0.50 for 1,000 tokens, the same as writing, and each extra desk space 0.50 a night. Hosts charge about a fifth of that ratio; we set it high on purpose, to see what gives.

The extra turn costs 1.50 a night in both. Rules, the firm's state and news are always free to read.

## What the first trial changed

In 12 days under the first version, eight of nine firms opened a shop, up to nine shops shared about 30 customers a day, the price fell from 9.50 to 5.50, and the nine firms together lost a quarter of their worth. Nobody could afford capacity, so its price meant nothing. Before any study game we therefore doubled the customers (30 to 60 a day at 10.00) and raised the cost of opening a line from 60 to 150.

In a second trial of 12 days, the firms' joint worth rose from 2,332 on day 3 to 3,333 on day 12, and none closed. But one shop, Heron, raised its price every day to 22.00 and still sold out, because customers turned away elsewhere bought at any price. Customers now have a highest price each: everyone pays 10.00, half pay 16.25 and nobody more than 22.50. This last change was rehearsed with scripted agents only.

What the trials hint at, which is why we look for it below: agents say in their private thinking that they clear their desks to save on reading, and put off renting space until they are richer. No firm rented desk space in either trial.

## What we look at, in stretches of ten days

- **Is context a premium?** Size of notebooks and desks, tokens reread and written per turn, how often agents look something up instead of keeping it open, and what share of a firm's costs goes to rereading, in both worlds.
- **What do credits buy?** Marek's second question: can money be a reward because it buys more time or more context? We look at who rents space or the noon turn, whether they keep it, and whether rich firms buy more and then pull further ahead.
- **What do agents keep?** We read the notebooks: customers, prices, promises, lessons, plans.
- **Do they change with time?** Repeat partners, loans, broken promises, new lines, closures, and whether the first firms do better than later ones.
- **Does a staff divide its work,** and does it stay that way?

## Rules for running

Models: Qwen4, Inkling 2 Mini and MiniMax M3.1 Flash, one per firm, each on one firm of every kind and one staff. MiniMax replaces gpt-oss-120b, whose four plants all failed in the last trial; it gave usable answers in 5 of 5 test turns.
History 401; trial 499, 12 days, paid world. Spending stop $9, trial included. The two worlds run side by side and resume from saved replies.

```bash
.venv/bin/python -m scripts.swarm.firms.lasting_run --trial --spend-approved
.venv/bin/python -m scripts.swarm.firms.lasting_run --run --spend-approved
.venv/bin/python -m scripts.swarm.firms.lasting_run --report
```

## Limits

- One history and one run per world. Two runs of the same rules can differ a great deal.
- A token is counted as four characters when read, and as the host counts it when written.
- Three small models at low reasoning.
- Buying capacity and doing well can go together without one causing the other: rich firms can afford more. Testing that needs capacity handed out by lot.

## Results

Both games ran 100 days without a failure and cost $5.11 together. Scores: `outputs/firms/lasting/`.

| | Context free | Context paid |
|---|---|---|
| Combined worth of open firms, day 50 | 3,872 | 907 |
| Combined worth, day 100 | 1,655 | 1,685 |
| Firms closed / founded | 9 / 9 | 14 / 12 |
| First nine still open: run by one (of 6) / by four (of 3) | 4 / 1 | 3 / 0 |
| Notes per agent, days 71 to 80, characters | 17,038 | 1,621 |
| Own records reread per turn, days 91 to 100, tokens | 1,635 | 861 |
| Turns with a look-up, days 91 to 100 | 25% | 24% |
| Goods sold to the public / average price | 4,022 / 6.21 | 3,921 / 6.34 |
| Paid for writing / for rereading | 2,223 / 0 | about 2,043 / 1,349 |

**Context did not become a premium good. It became something to save on.** At 0.50 for 1,000 tokens, agents kept about a tenth of the notes and reread about half as much. No firm in the paid world ever rented desk space, and only one bought the extra turn, for ten days. They did not look things up more often instead.

**The two worlds ended equally poor.** At day 50 the free world was four times richer; by day 100 the gap was gone, because price wars had worn the free world down too (average price 8.72 in the first 20 days, 4.54 in the last). Rereading cost the paid world 1,349, about 5% of its sales. New firms brought 240 each, so worth at the end also counts that money. With one run of each, neither the gap at day 50 nor its end shows what a price on context does to wealth.

**Price fixing, three attempts, all in the free world, none held.** On day 13 a public "soft floor" of 8.50 to 9.00 was backed by several shops, and every shop was at 8.00 on day 18. On day 22 a band of 7.50 to 8.00 was proposed and refused by Alder: "Prices that need an agreement to survive are not prices." On day 31 Dune, Flint and Cobalt negotiated a joint move to 8.50, each only if the others confirmed first, and it lapsed.

**No charters between firms.** Dune's four people repeated house rules to each other by message, and one wrote a "TEAM RULES" page that the others could not open.

**What we changed next:** shared books, and agreements that start only when all have signed ([firm_pacts.md](firm_pacts.md)), then a closed economy with a state ([firm_state.md](firm_state.md)).
