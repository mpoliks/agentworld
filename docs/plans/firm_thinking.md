# Paying for thought: an economy where thinking uses up resources

**Status: exploratory, written 2026-12-23 before these games ran. [Results](#results-2026-12-24) are at the end.** It follows the [ten games at four sizes](firm_scale.md). No hypothesis is registered and nothing here has a pass mark.

## What changes

1. **Shared customers.** Each shop used to bring its own customers, who hardly compared prices, so shops earned most whoever ran them. Now all shops share one pool of about 10 to 20 customers a day. Of two shops, one that is
   1.00 cheaper gets about two customers in three.
2. **Changing business.** A firm can open and close lines: a parts plant, a workshop, a storefront. Opening costs 60 and takes two nights; each line costs rent of 3 a night. A firm can switch, or do for itself what it now buys.
3. **Thinking costs money, and the firm decides together how to spend it.** Everyone always thinks. The firm pays for every token its people write, private thinking included, from the cash that also buys stock, wages and new
   lines. Everyone proposes a daily budget for every colleague, and each person gets the average of the proposals. Who runs out sits out until the next day. People can also save their thinking by waiting some turns.
4. **Staff can be sent home** or called back by the boss, so a firm chooses its size. Pay is per person.

Also: colleagues are now told about dividends, since a firm in the last games could not find its own leak.

## Games

Six firms, 15 days, three games per version with different market histories and seats. Each version adds one thing to the one before.

| Version | Shared customers | Can change business | Price of 1,000 tokens |
|---|---|---|---|
| before | | | 0 |
| shared | yes | | 0 |
| change | yes | yes | 0 |
| cheap | yes | yes | 0.25 |
| dear | yes | yes | 1.00 |

Then one game each with a staff of four per firm: free, cheap and dear. **Models:** Gemma 4 26B, Qwen4 35B, Inkling 2 Mini, gpt-oss-120b and Solar Mini 4.5, at low reasoning with up to 10,000 tokens a reply.
A first launch was stopped on day 2 because Nemotron 3.5 Lightning ran past the limit on 33 of 99 turns; gpt-oss-120b took its place and all games started again.
Spending stop: $5.

## What to look at

- **Shared customers:** do shops still take most of the gains, and do prices fall?
- **Changing business:** who opens what, do firms start doing everything themselves, and do the shops survive?
- **Price of thinking:** tokens and messages a day, how evenly a firm shares its budget, whether people wait, how many are sent home, and what firms earn after the bill.

## Limits

- Three games a version, and one for each staffed version, can suggest and not show.
- The price of thinking comes together with the budget and the choice to wait, so their effects cannot be told apart.
- Models can hardly steer how long they think within a turn. What a firm can steer is who thinks, how often and how many people it keeps. Wordy models cost their firms more, so luck with models matters.
- Free thinking still had a limit of 10,000 tokens a reply.

```bash
.venv/bin/python -m scripts.swarm.firms.costly_run --run --spend-approved
.venv/bin/python -m scripts.swarm.firms.costly_run --report
```

## Results, 2026-12-24

All 18 games finished; 0.6% of turns could not be read overall, and 2.8% in the worst game. Average change in worth over 15 days, in credits, by what the firm started as. Money spent on opening lines counts as gone.

| | Shops | Makers | Suppliers | All firms | All, before thinking bills and openings | Shop price | Tokens a game |
|---|---|---|---|---|---|---|---|
| before | +307 | -49 | -18 | +80 | +80 | 9.63 | 582,000 |
| shared | +248 | +37 | -52 | +78 | +78 | 9.05 | 586,000 |
| change | +23 | +29 | -73 | -7 | +50 | 8.50 | 585,000 |
| cheap | +102 | -8 | -86 | +3 | +40 | 8.83 | 265,000 |
| dear | +15 | -46 | -82 | -38 | +45 | 8.74 | 252,000 |
| staffed, free (1 game) | +84 | +52 | -115 | +7 | +67 | 8.81 | 2,100,000 |
| staffed, cheap (1 game) | +4 | -20 | -135 | -50 | +15 | 9.01 | 618,000 |
| staffed, dear (1 game) | -110 | -171 | -140 | -140 | -7 | 8.60 | 501,000 |

- **Sharing customers was not enough; entry was.** Shops still took most of the gains with shared customers. Once others could open a storefront, the advantage was nearly gone and prices fell further.
- **Shops did not die. Suppliers did.** In the 12 games where firms could change, 10 suppliers, 4 makers and 1 shop closed. Makers opened 14 storefronts, shops opened 14 workshops, and 16 parts plants were opened. Firms
  moved towards doing everything themselves, which left the original suppliers without buyers.
- **Paying for thought halved it, and trade by single agents held up.** Before bills and openings, firms made +50 with free thinking and +40 to +45 with paid thinking, on under half the tokens. Three games each cannot
  separate those numbers.
- **Staff did not earn their thinking.** With the same market and seats, single agents ended ahead of staffed firms at every price (+13 against +7, -20 against -50, +8 against -140). One game each.
- **Bosses sent people home at every price,** even when thinking was free: 4, 5 and 10 people at free, cheap and dear.

**Read with care**
- Dear thinking cost four times as much as cheap and was used about as much. Every boss was guaranteed 3,000 tokens a day, and the middle proposal was 3,000 for single agents. The guarantee probably set the level, so these
  games say little about how use responds to price.
- Each model wrote about as much per turn as before. Savings came from fewer turns. The two wordiest models, Gemma and Solar, went from 39% of turns to about 22%, so paid thinking also changed who acted.
- Fifteen days may be too short for a line that costs 60 to pay back.

Scores: `outputs/firms/costly/report.json`.
