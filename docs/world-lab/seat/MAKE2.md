# MAKE2 · Is there any saving at equal delivery?

Prospective analytical control following MAKE1. No hosted inference. A 2.00 kit costs 1.24 energy including extraction and three moves. At full yield, four kit gathers and five unaided gathers each deliver 15 energy. Each such pair of plans saves only 0.20 in gathering costs. Therefore seven full batches (105 gross) are the first multiple of 15 to save more than making costs. The maximum saving at this target is 0.16 compared with the unaided minimum of 35 gathers. No threshold benefit is needed because 28 uses leave 1.44.

Test whether the 105 target can actually be met on one constructed map. Retain MAKE1 seed, positions, price and weather. Use initial stock 45 and flow 3.30 at all three sites, capacity 50, regrowth 1 and default decay. These parameters give a favorable but finite native energy supply. Observe 40 days. After the same fabrication route, gather at most once per morning when the visible opening energy stock is at least 30 until 28 successful energy gathers. The unaided seat starts on the energy site and applies the same threshold immediately until 35 gathers. Both wait after reaching their target. Record any funding failure. Compare both floors, include inert production with the maker's schedule and track potential versus actual regrowth, clipping, stock-adjusted balances and attainment times.

An upper bound on the unaided final balance conditional on delivering exactly 105 and staying awake is 25 + 105 − 40 − 7 = 83. A full, funded kit route ending above this establishes an attainable private saving at fixed delivery. It does not show dominance in total wealth, unrestricted production, or any reason for cooperation. Report any difference in energy left on the site. No further map selection if either route fails.

## 40-day physical result · no model decisions

**Neither path reached 105.** The higher balance of the maker does not measure a saving at matched output. No replacement map was drawn. All seats stayed awake. Both activation floors agreed.

| Route | Energy gathers | Harvest | Closing balance | Remaining energy stock | Sum | Clipped growth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Unaided | 31 | 93.00 | 71.80 | 30.01 | 101.81 | 9.39 |
| Maker | 26 | 97.50 | 76.06 | 27.65 | 103.71 | 7.25 |
| Same maker schedule, inert kit | 26 | 78.00 | 56.56 | 39.01 | 95.57 | 15.39 |

The maker’s 4.26 balance advantage decomposes into 2.36 more site drawdown and 1.90 more combined energy. The latter reflects 2.14 less clipped growth minus 0.24 extra costs. The maker retained 1.48 kit. No terminal value was assigned to matter. The two paths optimize neither total extraction nor welfare.

### Post hoc impossibility check

With matched weather the first 39 nights supplied at most 87.08. Night 40 cannot fund an earlier action. Opening stock plus potential supply is therefore 132.08. The maker lost at least 2.41 to the cap during two input days because the first two nights supplied 7.41 into only 5 free units. The last of 28 full gathers would require 27 × 3.75 + 30 = 131.25 available across time. At most 129.67 could be available. The unaided route lost at least 8.74 in the first 12 nights with only one gather per day. Its corresponding requirement was 34 × 3 + 30 = 132. Both misses were structurally unavoidable under these paths. A different timing policy can change clipping.

Reproduce with [make_delivery.py](make_delivery.py). Apply a prefix supply bound before any future fixed-delivery test. Retire this target on this map.
