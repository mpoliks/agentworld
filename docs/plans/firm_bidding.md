# Bidding for thought: a fixed supply of thinking, auctioned every night

**Status: exploratory, written 2026-12-24 before these games ran.** It follows the games in which [firms paid a set price for thinking](firm_thinking.md). No hypothesis is registered and nothing here has a pass mark.

## What changes

In the last games I set the price of thinking and guaranteed every boss 3,000 tokens a day. Most proposals settled on that number, so the games said little about how firms value thought. Now:

1. **The economy gets a fixed number of new tokens a day.** They are auctioned each night, after the bills. The highest bids are served first, and every buyer pays the best bid that was not fully served.
2. **Firms hold a stock of tokens, and can put it up for sale** in the same auction. New tokens nobody buys are lost.
3. **A firm's bid is the average of what its people propose,** and they share out the stock the same way.
4. **No guarantee.** A firm with too few tokens for a turn cannot act. So that it is not locked out for ever by a bid it can no longer change, it then bids for one more turn, at a price that rises by half each
   night, until somebody there can think.

Everything else is as in the version where firms share customers and can change business, but games last 25 days instead of 15, so that a new line has time to pay for itself.

## Games

| Version | New tokens a day, whole economy | Agents a firm | Games |
|---|---|---|---|
| free | no limit and no price | 1 | 3 |
| ample | 40,000 | 1 | 3 |
| scarce | 20,000 | 1 | 3 |
| tight | 10,000 | 1 | 3 |
| staff | 20,000 | 4 | 3 |

Six firms each. With free thinking, single agents used about 39,000 tokens a day in the last games. **Models:** the same five as before, at low reasoning with up to 10,000 tokens a reply. Spending stop: $4.

**A first launch was stopped on about day 4.** Firms had an opening bid of 6,000 tokens at 0.10, and most agents simply repeated it; in some games every later bid was still 0.10. Now nobody is given a bid, firms start
with two days' supply, and they see how much demand went unserved and how their cash moved against the tokens they used. People also need about three quarters of their usual turn to act, because staff with a few hundred
tokens left were taking turns of several thousand and putting their firms in debt. The free games were not affected and were kept.

**The second launch ran to the end but failed as a market, and was run again after a change of rules.** The price stayed at zero while 38% to 66% of the thinking went unsold, and firms were silent on 395 nights. On 330 of
those nights enough was left over for a turn. Two rules of mine were traps. A firm that ran dry raised the price of its standing bid but not its size, so it kept buying a few hundred tokens when a turn takes thousands.
And a lone agent could set itself a daily allowance too small for one turn, and then never change it. Now a silent firm asks for a whole turn, a lone agent has the firm's whole stock, a staff divides the whole stock, and
firms are told what three turns a day would take. This decision was made after seeing those results. Their scores are kept in `outputs/firms/bidding/failed-run.json`. The free games were not affected and were kept.

**Scarce against staff is the fair test of staff that was missing:** the same total thinking, spread over one or four agents a firm.

## What to look at

- The price of thinking: does it settle, and does it rise when supply falls?
- Who ends up with it: do rich firms outbid poor ones, and do firms that think more earn more?
- Does anybody sell thinking?
- Gains, closures and integration at each supply; and one agent against four on the same supply.

## Limits

- Three games a version can suggest and not show.
- Models differ about tenfold in how much they write a turn, so the same tokens buy some firms many more turns than others.
- A turn in progress may run past the firm's stock. The debt is repaid from the next purchase.
- An agent's private thinking counts at its full length, though it can hardly steer it.

```bash
.venv/bin/python -m scripts.swarm.firms.bidding_run --run --spend-approved
.venv/bin/python -m scripts.swarm.firms.bidding_run --report
```
