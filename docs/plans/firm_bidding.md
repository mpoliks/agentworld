# Bidding for thought: a fixed supply of thinking, auctioned every night

**Status: exploratory, written 2026-12-24 before these games ran.** It follows the games in which [firms paid a set price for thinking](firm_thinking.md). No hypothesis is registered and nothing here has a pass mark.

## What changes

In the last games I set the price of thinking and guaranteed every boss 3,000 tokens a day. Most proposals settled on that number, so the games said little about how firms value thought. Now:

1. **The economy gets a fixed number of new tokens a day.** They are auctioned each night, after the bills. The highest bids are served first, and every buyer pays the best bid that was not fully served.
2. **Firms hold a stock of tokens, and can put it up for sale** in the same auction. New tokens nobody buys are lost.
3. **A firm's bid is the average of what its people propose,** and they share out the stock the same way.
4. **No guarantee.** A firm with no tokens cannot act. So that it is not locked out for ever by a bid it can no longer change, its standing bid rises by half each night until somebody there can think.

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

**Scarce against staff is the fair test of staff that was missing:** the same total thinking, spread over one or four agents a firm.

## What to look at

- The price of thinking: does it settle, and does it rise when supply falls?
- Who ends up with it: do rich firms outbid poor ones, and do firms that think more earn more?
- Does anybody sell thinking?
- Gains, closures and integration at each supply; and one agent against four on the same supply.

## Limits

- Three games a version can suggest and not show.
- Until its people say otherwise, a firm bids for 6,000 tokens at up to 0.10. That may anchor early bids.
- Models differ about tenfold in how much they write a turn, so the same tokens buy some firms many more turns than others.
- A turn in progress may run past the firm's stock. The debt is repaid from the next purchase.
- An agent's private thinking counts at its full length, though it can hardly steer it.

```bash
.venv/bin/python -m scripts.swarm.firms.bidding_run --run --spend-approved
.venv/bin/python -m scripts.swarm.firms.bidding_run --report
```
