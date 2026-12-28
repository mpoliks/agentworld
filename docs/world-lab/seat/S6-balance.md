# S6 · Where did the late inventory difference come from?

Post hoc accounting plan, after observing the day 16 mean and median. Use only archived day summaries for maps 55602–55609. No new histories, model calls or pilot. Verify common opening stock, daily matched weather and order, no recorded transfers, and agreement with S6.csv for gross energy gathered during days 5–12 and final inventory.

For the first seat in each arm, compute gross energy gathered G, net inventory change N and residual use R = G − N separately on days 5–12 and 13–16. Compare switch minus continuation within maps. Positive R differences mean greater net outflow outside recorded gathering. R is an accounting residual, not an identified cost. Check reconciliation in integer hundredths. Report means, medians, signs and leave-one-map-out sensitivity of the late gain and final difference. Do not select or exclude histories based on sign. This addresses whether the rebound reflects higher collection or lower net outflow. Position and competitive access need separate measurements. No efficiency, institutional or human interpretation.

## Reconciliation · 28 December

The rebound occurred **after the script took back control**. During days 13–16 it gathered more on four maps and exactly the same on four. Its residual use was higher on all eight. The average rebound therefore came from extra collection. The final inventory advantage has a different explanation. Over both windows together the temporarily delegated seat gathered slightly less on average (−0.424), but its residual use was lower (−2.315), leaving +1.891 units.

| Switch minus continuation | Mean | Median | Higher / equal / lower | Range of means omitting one map |
|---|---:|---:|---|---|
| Days 5–12 gathered | −6.828 | −6.655 | 3 / 0 / 5 | −8.763 to −4.787 |
| Days 5–12 residual | −2.835 | −3.040 | 0 / 0 / 8 | −3.091 to −2.669 |
| Days 5–12 inventory change | −3.993 | −2.710 | 3 / 0 / 5 | −5.860 to −1.924 |
| Days 13–16 gathered | +6.404 | +1.115 | 4 / 4 / 0 | +4.490 to +7.319 |
| Days 13–16 residual | +0.520 | +0.400 | 8 / 0 / 0 | +0.480 to +0.554 |
| Days 13–16 inventory change | +5.884 | +0.715 | 4 / 0 / 4 | +3.953 to +6.839 |
| Final inventory | +1.891 | −3.110 | 3 / 0 / 5 | −1.907 to +4.387 |

The final mean changes sign when one influential map is omitted. The rebound mean stays positive under every single omission. These ranges measure sensitivity, not confidence. The same eight histories support both comparisons. No new observations. To distinguish preserved resources from changed access, inspect local stocks and competitors at handback before interpreting the rebound.

Run `python3 balance.py PATH_TO_ARCHIVED_DAYS` with the private S6 summaries. The checks against the shared day 4 opening, paired order and weather, recorded transfers and public totals passed. [Original measurements](S6.csv) remain unchanged. The last two script rows are additional descriptive sums of the two windows.

[Handback site audit](S6-access.md) found that two of four rebounds occurred away from the starting site.
