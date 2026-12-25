# Why offers fail: what if offered goods are set aside?

Written before any of the 12 games was played.

## What was seen

In the two pilot games of `native_homes_games.md` (map 202, 8 days), nobody was told that trade helps, and yet the members made 254 offers. Others tried to take one 83 times. **4 swaps came about.** 65 of the 79 failures had one cause: the
swarm that made the offer no longer held what it gave. In this world an offer is only words. Twelve members live from one store, all act at once, and what one of them has offered in the evening, the others have used by the next day. The pilot
also failed its own test (too many asleep by day 8), so the 24 games planned there are not played.

So the question changes from "do they want to trade?" to **"can a swarm keep its word?"**

## Design

- Six new maps, 321 to 326, each played twice for 10 days: as it was (**near-2**: homes, 2 crowded sites a quarter, 30.00 of each raw thing) and with offers **set aside** (**kept-2**).
- Set aside: what an offer gives leaves the store when it is made, for all its times. It goes to whoever takes the offer, and back when it is withdrawn or after 4 days. It spoils as fast as the rest, so that offers are no way to save. An offer of more than the swarm holds is refused.
  The rules of that world say so in one sentence. Nothing else differs, and the rules still say nothing about trade being good.
- Models, seats and all else as in `native_homes_games.md`.

## Tests

The unit is the map; exact two-sided sign-flip tests over six maps (smallest p 0.031).

1. **Main:** settled swaps in a game, set aside minus not. Passed if the mean is above 0 and p is below 0.05.
2. **Second, only if the first passes:** share of member-days awake. A swap is not proof of a good life: setting aside may also starve a swarm.
3. Described: offers, tries to take one, swaps that leave both sides better covered by the scripts' reckoning, and who offers and takes, by model.

If the main test passes and swarms still die, the next thing to mend is how members of one swarm act together (joining away on day 1 what all of them need).

About $4; the ledger shared with the games before it stops at $18.
