# Homes solo challenge · 25 December 2026

**Scripted simulations — no LLM decisions.** Exploratory at 140cd66, same maps 101–132, four swarms per map. No new confirmation or inference. Original check reproduced all saved JSON values in a temporary directory with three workers. The five original tests and four additional characterization tests pass.

| Strategy | Member-days awake |
|---|---:|
| Original best of five per swarm | 62.31% |
| Stay at a productive site when ordered to work | 55.03% |
| Maximize immediate net strength from raw combinations | 33.61% |
| Allow recursive combinations to depth five | 38.70% |
| Best per swarm across original and additional runs | 65.49% |
| Original trade | 92.37% |

The stay policy uses horizon 8, the strength policies 15, selected after inspecting practice maps 1–10. Strength policies retain the original no-join movement orders and use the nominal laws without the pair-specific quirk. They prioritize strength gain over the immediate extraction displaced, starting with idle members. They can neglect specific needs. The envelope is an optimistic comparison assembled in hindsight from different games, not a deployable policy or an upper bound on all possible strategies. Even against this envelope trade leads on 31/32 maps and is at least as good for 121/128 swarm outcomes. The 128 outcomes are clustered by map.

## Engine checks

- The test explicitly sets reach 3. The constructor defaults to 4. Pin the argument.
- With all slots used once from pristine fill, quarter output is 89.48, 90.80 and 92.48 at 2, 8 and 16 sites. Terminal wear matches but the yield is collected before each wear increment. Equal slots do not isolate concentration from yield or spatial access. This matters for cross-layout interpretation, not a direct refutation of the within-layout comparison.
- A member at (4,2) joining a neighbour at (5,2) can end up four tiles from its new home (8,2). Movement is checked, membership change is not. Neither script uses this. Decide on a rule before interpreting model games.
- An invalid composition can cost 0.30 dun because payment precedes validation. Clarify attempted work costs in the screen. No engine changes.

Run from the root with the project environment. The comparison prints aggregate days in map order, including each strategy and the envelope. Divide sums by 84,480 for the overall shares.

```bash
OPENBLAS_NUM_THREADS=1 python -c 'from scripts.astra.homes_solo import compare; compare()' > /tmp/solo-check.json
cmp docs/research/homes_solo.json /tmp/solo-check.json
python -m pytest -qs scripts/astra/test_homes_solo.py engine/tests/test_native_homes.py
```
