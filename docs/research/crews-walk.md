# Recipient timing in Crews · 1 January 2027

Exploratory audit after [the 1752 report](https://github.com/mpoliks/agentworld/issues/55#issuecomment-8291471157). Public plain records at f01ad53. No world replay or new model decisions.

## What changes on 1751

Of 736 participant-to-participant give records, 48 direct transfers (44 distinct day/hour/sender/recipient combinations) occurred strictly inside a recipient walk. Fifteen of 101 original swap matches touched them. Removing those transfers leaves 86 intact matches. Running the same greedy matcher again gives 90, because alternative pairings become possible. Even the wider exclusions retain substantial exchange.

| Cumulative exclusion | Give rows omitted | Original matches retained | Rematched | Recurring supplier pairs | Hubs | Hubs using purchases |
|---|---:|---:|---:|---:|---:|---:|
| None | 0 | 101 | 101 | 20 | 8 | 6 |
| Strict walk | 48 | 86 | 90 | 18 | 8 | 6 |
| Include endpoints | 49 | 86 | 90 | 18 | 8 | 6 |
| Include queued moves | 65 | 77 | 82 | 18 | 8 | 4 |
| Include order overlaps | 66 | 77 | 82 | 18 | 8 | 4 |

Machine 24 remains the only balanced withdrawal candidate, with zero qualifying cofunding cases throughout. Neither result establishes ownership. Retained construction and stock events were fixed by design. Their invariance cannot establish robustness to an engine change.

## Rule and checks

In log order collect every direct move by day and recipient. Flag a direct give if a previously logged interval contains its timestamp strictly. A later queued move can already have replaced the destination in memory. Keeping just the latest move gives 41 on 1751 and 48 on 1650. Keeping every interval gives 48 and 83 respectively, verified independently by joining transfer rows back to walks. **The reported 46 on 1650 remains unreconciled.** Compare event IDs before interpreting differences. On 1650 the strict exclusion changes 159 swaps to 131 after rematching, 20 recurrent pairs to 17.

Times are rounded to hundredths. Separate endpoint ties, then transfers before the most recently logged departure outside any walk, then overnight order tallies whose first-to-last tick range overlaps a walk. Those tallies can include gaps or multiple deliveries. The broadest screen drops an entire overlapping row. It can include machine transfers. It never treats nightly log position as delivery time. Only give rows are excluded. The 1752 standard-price blow falls inside a walk, and both prices have five strict give flags each. These short histories cannot identify a price effect.

A flag measures timing exposure. The giver may still be within reach of the origin or route. Sender movement, carried machines, visibility and downstream reactions need separate study. No budget or inventory is rebalanced in this deletion diagnostic. It cannot predict a corrected economy.

Run from repository root with Python and the project dependencies.

```sh
python -B -m scripts.swarm.native.crews_walk outputs/native/whole/*crews*.json
python -B -m pytest -q engine/tests/test_native_crews_walk.py
```
