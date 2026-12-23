# Paying for thought: an economy where thinking uses up resources

**Status: exploratory, written 2026-12-23 before these games ran.** It follows the [ten games at four sizes](firm_scale.md). No hypothesis is registered and nothing here has a pass mark.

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
