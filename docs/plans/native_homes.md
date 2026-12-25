# A world in which trade can pay

The swarms of `native_hive.md` never traded, and in their world they had little reason to ([why_no_trade.md](../research/why_no_trade.md)).
Before any model plays again, this looks for a world in which trade pays, with scripts only, at no cost.

## The world

`scripts/swarm/native/homes.py`: four swarms of 22 on 11 by 11 tiles, 30 days, with everything from the world of swarms, and three facts more.

1. **Homes.** A swarm's store lies at its home, in the middle of one quarter. No member can go further than 3 tiles from it, because what it lives on
   reaches no further. Who leaves to be a swarm alone is at home where it stands.
2. **Four needs every day.** Being awake takes 0.30 amber and 0.30 chalk, acting takes 0.30 blue, a piece of work takes 0.30 dun. Without enough
   to think, a member does nothing that day. As before, a thing of another nature gives a fifth.
3. **Even ground, unlike goods.** Each quarter holds one raw thing, with 32 shifts a day and 3.00 a shift at best. Stores start equal.

**Crowding** is set apart from all that: the same 32 shifts lie on 2, 8 or 16 sites in each quarter. A shift wears a small site more than a large
one, so packing does not change what the ground can give.

The rules name no market, and will not tell the agents that trade helps.

## The scripts

Both know all laws of joining and give each member what then helps its swarm most. The trading script does the same, and sends one member of each
swarm to the middle of the world. It offers a swap if both sides gain by their own reckoning, and the other side takes it the next day if that still
holds. Offers, answers, distance and freight go through the engine like anybody's.

Each script has one setting, how far ahead it values its stores. On practice maps 1 to 10, five values were tried for each: 4 days was best for
trading, 8 days for living alone.

## Pass, fixed before maps 101 to 132 were played

With reach 3 and 8 sites a quarter, on 32 new maps, trading at 4 days is set against living alone. To favour living alone, each swarm on each map
gets the best of its five settings, chosen afterwards.

- **Trade pays** if the mean difference in member-days awake is above 0 with p below 0.05 (sign-flip test over maps, 20,000 random flips), **and** at least 80% of the
  128 swarms are awake for as many member-days or more when they trade. The first alone could hide that some swarms pay for others.
- The same is shown, not tested, for 2 and 16 sites, for scripts that never join things, and for a world without the limit of 3 tiles,
  in which trade should add little.
- Also shown: what happens to one swarm that keeps to itself while the other three trade.
