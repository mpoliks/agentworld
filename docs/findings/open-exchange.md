# How much bilateral exchange recurs?

Exploratory analysis of two published 30-day model histories. The screen was designed after reading 2102. Each map has a different rule set. These are two cases, and pairs sharing a participant are dependent.

| Direct person-to-person flows | 2101 | 2102 |
|---|---:|---:|
| Positive give events | 310 | 203 |
| Distinct unordered pairs | 121 | 67 |
| Sent something both ways | 26 | 15 |
| Non-energy item one way and energy back at some point | 20 | 6 |
| Same orientation on at least two distinct days per direction | 3 | 2 |
| Both directions on at least two common days | 2 | 1 |
| Common-day screen after omitting the most active pair | 2 | 0 |

Drue and Sabe account for 42/203 handovers (20.7%) in 2102. Sabe sent 10.20 coal, 10 clay and 2.07 stone. Drue sent 5.50 energy plus materials, including 1 coal. This pair alone passed the common-day screen. The [account of the alleged ingot](../plans/open_world_2102.md) makes this case especially useful. Regular deliveries can sustain work even when the supposed product remains unverified.

The other repeated pair, Flax and Orrin, illustrates why timing matters. Flax sent ore on days 2 and 10. Orrin sent energy on days 9, 16, 19 and 21. A common-day screen misses the reported day 9–10 deal. The loose screen can join unrelated gifts. Neither establishes payment, intent, or ownership. In 2101 the two common-day pairs both involved Kern, so even those examples share a participant.

For a future replay, trace the chain from claim to independent inspection, material delivery, production and settlement. Record missing links. Keep transport costs fixed when testing recall alone, since the latest revision changes walking costs and visibility too.

## Reproduction

Run from the project root with Python.

    python -m scripts.swarm.native.open_exchange outputs/native/whole/open-2101.json outputs/native/whole/open-2102.json
    python -m pytest -q engine/tests/test_native_open_exchange.py

[Results and input hashes](open-exchange.json) use integer hundredths. Include all named minds including newcomers, exclude self-transfers, machines, take actions and speech. Rank pairs by event count with lexical tie breaking. Omitting the busiest pair only removes its rows from the summary. It does not simulate its absence.
