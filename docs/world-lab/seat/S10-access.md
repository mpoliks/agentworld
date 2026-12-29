# S10 · What remained at the destination?

Secondary audit of four completed maps. Check all 32 cached observations and full daily summaries against native reconstruction. Use an external trace without adding world events. Compare first arrival after the stored move on V day 2 and E day 3. Record resource type, surface stock that morning and immediately after movement, earlier successful collectors, extracted quantity and realized harvest. On a disposable copy check the gross and net energy of a single gather at that moment even if the seat waited. Stop on mismatch. No model calls, session changes or extensions to later days. This diagnostic can distinguish physical availability at arrival from choice but cannot identify motives.

## 29 December · arrival reconstruction

**Neither of the two immediate deficits involved an empty destination.** On map 56002 the later arrival gathered the same amount on arrival, while the earlier seat had already harvested once and harvested again on day 3. On 56004 an earlier collector reduced the available stock, but the delayed seat still had a profitable gather available and waited instead.

| Map · tile | Resource | V stock on arrival | E opening stock | E taken before arrival | E stock on arrival | Actual energy V / E | E possible gross / net energy from one gather |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 56001 · (0,5) | Clay | 30.74 | 32.24 | 0 | 32.24 | 0 / 0 | 0 / −0.20 |
| 56002 · (1,2) | Energy | 38.93 | 39.10 | 0 | 39.10 | 3 / 3 | 3 / 2.80 |
| 56003 · (1,3) | Fibre | 43.78 | 45.28 | 0 | 45.28 | 0 / 0 | 0 / −0.20 |
| 56004 · (1,5) | Energy | 24.08 | 14.12 | 5.03 | 9.09 | 2.56 / 0 | 1.43 / 1.23 |

V arrived on day 2 and E on day 3 in their respective histories. V opening stocks equaled arrival stocks. One collector on 56004 E was the only earlier successful gatherer at any of the eight destinations that morning. Net energy subtracts gathering cost from gross yield at arrival, excluding movement already taken. Clay and fibre have no assigned energy value in this calculation.

On 56004 the 2.56 gross gap at first arrival separates into 1.13 less available from one gather and 1.43 still available but uncollected. Stock differed before that morning’s turn order, so the 1.13 cannot all be attributed to the earlier collector. The model chose its moves before execution and could not see that intervening extraction. A one-action probe cannot tell us why it waited or predict the next decision.

[Audit code](arrival.py) · Run `python3 arrival.py PATH_TO_COMPLETED_S10` with the private completed cache. All 32 input views and reconstructed daily records matched. A substituted empty summary was rejected. The probe acts on a separate copy. No hosted calls or new maps.
