# Members that act one after another

Written before any of these 12 games was played, and after the 12 games of `native_offers.md`, which are the comparison and whose results are known.

## Why

In those games nearly every swarm was asleep by day 6 to 10. On day 1 its members, all acting at once and unseen by each other, joined away the raw things all of them needed; after that three quarters of all strength
went to needs it did not fit. Our guess: they starve because they cannot see each other act. That is also our best guess at why there is no trade: a swarm in collapse has nothing to give.

## Design

- The same six maps, 321 to 326, 10 days, the same models and seats, 30.00 of each raw thing, homes, 2 crowded sites a quarter.
- **One change: turns.** Each day the members of a swarm act one after another, in an order drawn anew. Each sees the store as those before it have left it, and one line that says who joined, offered or works where that day. One sentence in the rules
  says so. Swarms act side by side as before; an offer still opens the next morning.
- Played without (**turns-2**) and with (**both-2**) offered goods set aside. With the 12 games before (**near-2**, **kept-2**) that makes every map in all four ways.

## Tests

The unit is the map; exact two-sided sign-flip tests over six maps (smallest p 0.031).

1. **Main:** share of member-days awake, turns minus at once, averaged over set aside or not. Passed if above 0 with p below 0.05.
2. **Second, only if the first passes:** settled swaps in a game, the same way.
3. Described: awake on the last day, shifts, offers, swaps that leave both sides better covered, how much is spent on the wrong need (by replay), and set aside or not among the games with turns.

If swarms still collapse although they see each other, the rule of one fifth is the next suspect. If they live and still do not trade, we read why their offers are not taken. Turns also let a member see more, so
we cannot say whether it is the order or the sight of the others that helps; both are what "acting as one" means here.

About $2, from the same ledger, which stops at $18.

## Result

**Both tests passed**, 25 December 2026, `outputs/native/turns.json`. Means of six maps:

| Per game | At once | Turns | At once, set aside | Turns, set aside |
|---|---|---|---|---|
| Member-days awake | 57% | **86%** | 55% | 73% |
| Swaps | 0.33 | **9.7** | 0.33 | 1.8 |
| of them, better free-stock coverage for both | 0.17 | 4.7 | not comparable | not comparable |
| First members awake on day 10, of 48 | 2 | 25 | 5 | 18 |
| Shifts | 125 | 253 | 101 | 156 |
| Offers | 89 | 169 | 14 | 43 |

1. **Main test, days awake:** +24 points for turns, better on 6 of 6 maps, p = 0.031, the smallest that six maps allow.
2. **Second test, swaps:** +5.4 a game, more on 6 of 6 maps, p = 0.031.
3. Described: with turns, setting offered goods aside went with fewer days awake, by 13 points, on 6 of 6 maps. A swarm short of something cannot spare what lies waiting in an offer.

**The same members, in the same world, traded once they could see each other act.** Nothing in their rules says that trade helps.

### Limits

- **Half of the swaps come from one map.** Without set-aside, the six maps had 30, 9, 0, 2, 9 and 8 swaps. On map 321 the swarm Tove, rich in chalk, sold it nearly every day, first for amber and then for dun.
- **The games at once came first**, and their results were known when this was planned. The maps are the same, but not new.
- **They still wane.** Even with turns, about half of the first members are asleep by day 10, and 10 of 24 swarms are wholly asleep. Most offers still fail: 336 tries met goods that were gone.
- **Our story of day 1 was too simple.** Members joined as much on day 1 with turns (112 units a game) as at once (116). By replay, day 2 then lost far less to needs it did not fit (37 units of strength a game, against 135). So what changed may be which things were joined, and that they spread over the
  sites (twice the shifts), rather than how much they joined.
- Turns give both an order and sight of the others. We cannot tell these apart.

### Seen in the logs, leads only

- **Something like a going rate.** Tove asked 1.2 to 2 chalk for each amber or dun, called some offers "standing", and one spoke of "any ratio at least this good". On map 325 "3 dun for 2 chalk" was offered as repeatable, and taken three times in a day.
- **The mix of minds matters.** Without set-aside, Qwen4 and MiniMax made most offers, and MiniMax took the most (25 of 58), then Inkling (20).

## Recounted by Roberto, 25 December

[Their audit](https://github.com/mpoliks/agentworld/blob/6bf2523/docs/research/turns_review.md) counts the days awake again from the archive and corrects a denominator: in one game (kept, map 326) a being made on day 1 founded a home, so that our count took 60 founders where there were 48. With that put right: 56.4% to 79.4% awake, swaps 0.33 to 5.75, both up on all six maps, p = 0.031 each. The result stands.
