# Many minds or one mind: the repeat on eight new maps

Fixed before any of these maps was played by a model. The first game of each kind, and how the world works: `native_hive.md`.

## Question

On map 1, swarms whose 30 members each decide for themselves were awake for 2,622 of 2,700 member-days. Swarms steered by one
planner reached 1,726. That is one map. Does it hold on others?

## Design

- **Maps:** seeds 2 to 9. On each, `hive-many` and `hive-one` are played once, 30 days, 3 swarms of 30. World, rules, prompts,
  model (Inkling 2 Mini at Prime Intellect, fp4) and settings are those of map 1. Map 1 is not counted.
- **Main measure:** member-days awake on a map, many minus one.
- **Test:** exact two-sided sign-flip test on the eight differences. With eight maps the smallest possible p is 0.008.
- **We say it holds** if the mean difference is above 0 and p is below 0.05. We say it is reversed if the mean is below 0 and p is
  below 0.05. Anything else is "not settled", and the mean and all eight differences are given.
- All eight maps are scored together, once. No map is dropped, replaced or played again because of how it came out.

## Looked at, not tested

Awake on the last day, force, trades, gifts, members leaving, and the cost of each side. Anything striking in the logs is a lead.

## What this cannot show

- The many use about 15 times the money. If they win, the win is not for the same money. The next study should give the planner more
  thinking, or several looks a day, until both cost the same.
- One model. All members think alike, and a planner built on a stronger model might do much better.
- The maps differ only by seed; the numbers of this world are ours.

## Faults

A game that is cut off goes on from its last saved morning. An unreadable reply means that nothing is done that day, by one member in
`hive-many` but by a whole swarm in `hive-one`; the log counts them, and the write-up must say how many there were.

Cost: about $1.20 a map, so about $9.50. The runner stops before $12.
