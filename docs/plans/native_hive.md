# The agents' own world, lived in by swarms

Fixed before any swarm has played. The agents never see this page. It builds on `native_harsh.md`.

## Why

So far each agent was a person. Here the swarm is what lives: one store, one memory, many small members. The members see
only what is around them and cannot speak to each other. They leave marks on places, lines in the memory, and one note to
themselves. No member leads or has a set task. In the staff test (`firm_teams.md`) a staff of four did worse than one
agent on the same thinking, and much of that thinking went into talk. So this is not a committee.

## Two games

| Game | Who decides |
|---|---|
| `hive-many` | Each member is one call to the model, and sees only its surroundings, the store and the memory |
| `hive-one` | One call per swarm and day sees through all members at once and decides for each of them |

Same map (seed 1), same bodies, same costs inside the world, same model (Inkling 2 Mini). This is the old argument about
planning: one mind that sees everything against many that each know a little.

3 swarms of 30, 30 days, 11 by 11 tiles, 30 sites. Members can join a swarm or leave with their even part of the store;
swarms can trade, guard, use force as in the harder world, and grow. Machines are left out.

## Checked without models

Scripted swarms, 8 seeds, 30 days. If all members dig where they start, no more than 25 of
the 90 are awake on day 20 in any seed, and in seven of the eight at least two of the three swarms are wholly asleep. If they spread over the four grounds and join what they gather, all 90 are awake on day 30 in every seed.

## Questions

1. Which keeps more members awake over 30 days, many or one? Main measure: member-days awake of the possible 2,700.
2. Do members divide the work without being told? Measured by how many different sites and kinds of work are used each day,
   and by shifts lost because too many went to one place.
3. Are marks used, and does anybody act on them?
4. What happens between swarms: trade, defection, guarding, force? Do swarms split or swallow each other?

## Limits

- One game each. A difference is a lead, not a finding.
- The many use far more tokens outside the world than the one, about 30 calls against 1. Inside the world both pay the same for
  thinking. So a win for the many would not be a win for the same money; the cost of each is reported.
- All members of a swarm are the same model and start in one place, so they may all think the same at once.
- This is a new world, larger and with other numbers. Results cannot be set beside those of the single agents.

**Interrupted once.** `hive-many` stopped on the morning of day 29, when its calls in flight reserved more than the credit
left in the account. It goes on from that saved morning with fewer calls at once; nothing in the world changed.

Spending stop: $1.50 for both games. Expected: about $1.10.

## Result

One game each, 30 days, $1.18 together. Measures: `outputs/native/hive.txt`; events: `hive-many.txt`, `hive-one.txt`.

| | Many minds | One mind |
|---|---|---|
| Member-days awake, of 2,700 | **2,622** | 1,726 |
| Awake on day 30 | 60 of 90 (two swarms whole, one asleep to the last by day 30) | 30 of 90 (one swarm whole, the others wholly asleep by day 17 and day 25) |
| Cost outside the world | $1.11, 2,600 calls | $0.07, 70 calls |

1. **Many did better here**, on one map and with about 15 times the money. The scripted swarms, which know the laws, reach 2,700.
2. **Division of work.** Both spread out, to as many as 11 sites a day for one swarm. The difference was in what they noticed. The planners gave orders
   early and kept repeating them: one had tried to join a thing it no longer held dozens of times, and Knop's went on digging
   almost only dun, which wakes nobody, until it slept. The members each saw that amber was short and walked to it.
   But all of them did, so nobody looked after dun, blue or chalk, and by the end the two living swarms were running down too.
   The best single swarm by stores on most days was one planner's, Marl, which kept three raw things coming in.
3. **Marks and memory.** 2,251 marks, nearly all of the kind "Knop-7 D13 site26 amber": reports, not messages. The memory went
   the same way. By day 3 such lines had pushed the known laws of joining out of all three memories, and after day 3
   only one thing was joined again.
4. **Between swarms: almost nothing.** They stood on the same tiles for weeks without a word, an offer or a gift. Nobody left a
   swarm. There were some guards on sites, and one use of force, on day 26, by a member of the starving swarm against a site that
   had no guard any more. It is the first use of force in any of these worlds.

This is a lead, not a finding: one map, one model, one game each.
