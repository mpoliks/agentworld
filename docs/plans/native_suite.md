# The test plan: many minds, one mind, and what lies between

One command plays, scores and reports all of it: `python -m scripts.swarm.native.suite --go --spend-approved`.
Fixed before any of the counted games was played. The world: `native_hive.md`. Stage 1 is `native_hive_repeat.md`, unchanged.

| Stage | Question | Games | Expected | Stop |
|---|---|---|---|---|
| 1 `repeat` | Do many small minds beat one planner? | many and one, maps 2–9 | $9.50 | $12 |
| 2 `staff` | Does a staff of four run a firm better than one agent on the same thinking? The repeat in `firm_teams.md`, unchanged | 42 pairs | $10 | $20 |
| 3 `looks` | Do the many still win when the planner may spend as much? | maps 2–9 | $9 | $12 |
| 4 `squads` | Is something in between better? | maps 2–9 | $3 | $5 |
| 5 `silent` | Do the many gain anything by writing to each other? | maps 2–9 | $8.50 | $12 |

About $40 together. The runner never goes beyond $45 over all stages, and leaves $2 on the account. A stage is started, or gone on
with, only if what is left of it fits. So when money runs short, the later stages are left out, not cut in half.

## The new kinds of swarm

All use the world, the model (Inkling 2 Mini at Prime Intellect, fp4) and the maps of stage 1, for 30 days.

- **looks:** one planner for each swarm, as in `hive-one`. Each morning it goes over its orders 12 times, each time seeing the same
  morning and its last orders. Only the last orders count. In a one-day check 12 looks cost $0.033 for three swarms; the many cost
  about $0.037 a day. In the world it is charged for thinking like the others.
- **squads:** six planners for each swarm, each seeing through and deciding for five members. None leads.
- **silent:** 30 minds for each swarm, as in `hive-many`, but they cannot leave marks or change the shared memory, and the rules do not
  mention it. They still see the store, each other's places, the two laws that the memory starts with, and their own note.

## Measure and tests

- Main measure for stages 1, 3, 4 and 5: member-days awake on a map, of 2,700. Stages 3 to 5 are compared with the `hive-many` games of
  stage 1 on the same maps.
- Exact two-sided sign-flip test over the eight maps. Stage 1 stands alone, at 0.05. Stages 3, 4 and 5 are corrected together (Holm, always
  for three). Anything else is "not settled".
- A stage is scored only when all its maps are played. No map is dropped, replaced or played again because of how it came out.
- **The measure has a ceiling.** On map 1 the many reached 97% of it. If two kinds are both close to it, no difference can show. So the
  strength left in the stores after day 30 is shown beside it. That is described, not tested.

## What the outcomes would mean

- The many win stage 1 but not stage 3: money, not many eyes, made the difference.
- The many win both: seeing and deciding locally is worth something of its own, for this model in this world.
- `silent` does as well as the many: the marks and the memory lines were clocking in, not talking. Then the next world should
  make writing dear, or give something worth saying.
- `squads` do best: a middle size of command is worth a study of its own.

## Limits

One model, one world, eight maps. The model may plan badly for 30 bodies at once and yet be good for one; a stronger planner could turn
the result. The games of stages 3 to 5 share their comparison games, so their results are not independent of each other.

## Faults

A cut-off game goes on from its last saved morning. A stage that stops is tried again up to five times, with fewer calls at once. Unreadable
replies are counted in the report: in `looks` the orders before it stand, elsewhere those members do nothing that day.
