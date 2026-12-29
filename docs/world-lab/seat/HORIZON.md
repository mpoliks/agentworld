# Does moving together always waste resources?

**Scripted calculations — no LLM decisions.** Post hoc sensitivity of [CROWD](CROWD.md). Both seats have already gathered twice at the same site. On the next morning each commits either to stay or to move to the untouched site. They use remaining slots to gather, then gather three times each morning without reconsidering. No regrowth. The [calculation](crowd_horizon.py) averages every order of execution on each subsequent day.

| Days committed | Both stay, each | Stayer if split | Mover if split | Both move, each |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 2.23 | 2.68 | 2.32 | 2.03 |
| 2 | 2.05 | 4.46 | 5.72 | 4.26 |
| 3 | 0.45 | 5.53 | 8.08 | 4.08 |
| 4 | −1.15 | 4.10 | 9.60 | 2.48 |

At 18 starting units per site, moving together beats staying together from the second day onward. A split remains preferable for both. In one day each would rather stay and let the other leave. Over two days each would rather be the one who leaves. A visible convention such as the alphabetically first name moving selects a split without a message. The convention would be imposed. It gives the same person the smaller payoff at one horizon and the larger payoff at another.

[Stock calculation](crowd_stock.py) varies starting stock from 0 to 50 at 0.01 resolution. For one day after the collision the main interval where each prefers the opposite action to their neighbor is 6.53 through 32.47 inclusive. Within that range, moving together loses to staying together from 11.05 through 32.47. There is also a narrow 0.13–0.23 interval with both properties where repeated harvesting of empty sites incurs fees. Fourteen native checks cover boundaries and reference values.

These are restricted commitments. A longer commitment changes the number of attempts and the loss from depletion. It does not show greater foresight by any participant. Waiting, changing sites later or stopping at depletion may dominate the imposed rules.
