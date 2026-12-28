# S6 · Did the collector return to a fuller site?

Post hoc diagnostic following [the balance check](S6-balance.md). Four maps showed greater collection after handback and four tied. Before inspecting physical locations, fix these checks for the same eight pairs, excluding the pilot.

Reconstruct the completed actions offline. Stop on any missing answer, changed view or mismatched daily record. Never issue a request. Observe without adding native log events. Use the same day's opening stock at each coordinate before any action. Compare switch minus continuation.

* On morning 13 compare total accessible surface energy across the map, the stock at the common morning 5 starting site and the seat's position. Deep stores are unavailable to these collectors.
* On days 13–16 compare the first energy site actually gathered from each day, counting a zero-yield gather as access. Record whether the sites coincide, how much was there at opening and just before the seat gathered, and how many distinct other collectors gathered there earlier that day. Report missing access separately.
* For different sites, split the opening stock difference into the change at the continuation site plus the difference between sites in the switched world. This decomposition depends on reference arm. Check the reverse reference as well. If the two arms gather at the same place with the same preceding competition and opening stock, inspect action counts before attributing a difference to allocation.
* Compare total energy gathered by all eight seats over days 5–16, and separately over days 13–16. A gain for one seat can coincide with a loss for others. Compare maps as units. Day counts describe exposure only.

No claim of causal mediation. This is a fixed set of recorded decisions. A controller could have acted differently under other site stocks.

## Result · 28 December

**Two different routes to recovery.** On two maps the returning script collected more from the original site. On two others it collected elsewhere throughout the four days. The latter two contributed 37.05 of the 51.23 extra units (72%). On both of those maps the original site was fuller but total surface energy was lower. Local preservation alone cannot explain what the returning script collected.

| Morning 13 and later | Maps | Mean change at starting site | Mean map stock change | Mean extra collection by seat, days 13–16 |
|---|---:|---:|---:|---:|
| Same site, higher harvest | 2 | +12.14 | +12.14 | +7.09 |
| Other site, higher harvest | 2 | +10.04 | −3.46 | +18.525 |
| Same site, tied harvest | 4 | 0 | −1.0375 | 0 |

All 32 matched days had a recorded gather in both arms. Opening positions on morning 13 differed on four maps. The number of earlier collectors at the first gathered site matched on every day, with 17 earlier collector appearances per arm. The amount already taken varied. Across the 32 paired days the summed opening advantage was 226.45 energy units and the advantage just before gathering was 225.79. These are repeated stock readings, not production. Gather counts differed on two days. No harvest difference occurred with identical site, opening stock, preceding collector count and prior extraction.

On the eight days with different sites, comparing the original location across worlds gives +101.68 summed stock difference and changing locations within the switched world adds +54.20. Changing locations in the continued world first gives +349.97 and comparing the new site across worlds gives −194.09. Both decompositions yield +155.88. Even the sign of the fixed-site comparison depends on which site we use.

Across all eight seats, days 13–16 harvest rose by 6.521 units per map on average (four gains, four ties). Days 5–16 averaged +5.101, with three gains, four ties and one loss. Median zero. Other seats together gained 5.525 on average over days 5–16. Gross harvest does not measure welfare. Nor do these observations establish purposeful conservation. A useful next control would match inactivity while varying relocation.

Run `python3 access.py PATH_TO_COMPLETED_S6`. The read-only reconstruction checked 64 hosted views and 224 daily records including shared days. Only the eight completed pairs entered. No new model decisions. The program reports integer hundredths for energy and counts for events. The starting-site identity cross-check was added after the initial diagnostic.
