# When does control of a site buy more time?

**Scripted simulations — no LLM decisions.** Prospective exploratory study. [Plan 5bb65f3](../../plans/h6_access_supply.md) · [Runner 84b957f](../../../scripts/astra/access_supply/run.py) · [Maps](maps.csv) · [Contrasts](effects.csv)

**Low renewal was sufficient for a large survival gain even without a downward trend.** With high renewal everyone survived through the study, yet closing one site still increased its beneficiary's gross energy receipts by 101.82 on average. A transfer advantage can persist after the measured survival difference reaches zero.

## Matched outcomes through 480 nights

| Surface energy schedule | Focal days open → closed | Closure effect in days [95% interval] | Both at 480 | Extra grant energy |
|---|---:|---:|---:|---:|
| Declining D |166.22 → 302.19|+135.97 [91.97, 179.96]|0/32|+76.90|
| Steady low L |178.44 → 336.38|+157.94 [72.76, 243.11]|5/32|+71.39|
| Steady baseline S |460.22 → 468.63|+8.41 [−28.86, 45.67]|29/32|+79.45|
| Steady double H |480 → 480|0 observed, all capped|32/32|+101.82|

**Primary result.** Switching from declining to steady baseline reduced the within-map closure advantage by 127.56 days on average (S minus D −192.89 to −62.23, 95% paired t interval). It shrank on 28 maps, grew on three and tied on one. Under S only three pairs differed, ranging from −364 to +333 days. The remaining effect is unresolved. H tells us nothing about survival beyond 480 nights. The low steady versus declining difference of +21.97 [−68.44, +112.38] cannot establish equivalence.

| Schedule | Total energy gathered open → closed | Mean participants alive at end open → closed | Other grantees, days change | Ungranted peers, days change | All, days change |
|---|---:|---:|---:|---:|---:|
|D|7048 → 7035|0.031 → 0.125|−8.08|−3.07|+0.43|
|L|7079 → 7053|2.656 → 2.625|−13.29|+0.32|+0.65|
|S|22228 → 22214|14.531 → 14.625|+0.71|−3.67|−1.16|
|H|41186 → 41335|24 → 24|0|0|0|

Similar aggregate energy gathered in D and L conceals differences in distribution. With open sites, unendowed peers averaged 87.67 days in D and 45.43 in L. Early scarcity may matter differently by role. This is descriptive. All nonconstant population mean closure intervals include zero.

## Scope

The [earlier design](../access_time/README.md) fixes 24 scripted builders, 12 randomly assigned finished machines, one focal site and 11 other grants. In OO builders can place alongside the initial digger. BO counts just the focal grant as occupying its site, including for its beneficiary. The rule prevented a new placement there on 31 of 32 maps in each schedule. Nobody decided whether to exclude others. Receipts measure transfers from the grant, before costs. They do not measure wealth, welfare or intentions.

D multiplies the day's surface energy renewal by 0.991 raised to the day. S and H use 1 and 2. L uses 0.230799744, the 480-day mean of D weighted by the engine's seasonal multiplier. This matches nominal cumulative supply before droughts, rounding, saturation or early extinction. Initial stores, finite deep deposits and non-energy flows stay fixed. Behaviour and subsequent random draws may diverge. The comparison cannot identify a universal scarcity threshold.

32 independent maps 920100–131, each with eight games, 256 total. Landmarks at 120, 240 and 480 share trajectories. Count mornings alive including sleep. Paired t intervals use 31 degrees of freedom. Other than S minus D for focal days at 480, intervals are descriptive. In the contrasts file first and second are OO and BO for single schedules. For S−D they are the D and S closure effects respectively, analogously for L−D and H−S. Signs count numerical changes.

## Reproduction

The default matched the previous runner on development map 920000. Two CPU workers completed the held run in 264 seconds. All 768 landmark records passed population accounting and all 273 mean contrasts and standard errors were independently recomputed. Use fresh output paths, resuming only the same revision.

```sh
d=$(mktemp -d)
python -m scripts.astra.access_supply.run dev "$d/dev"
python -m scripts.astra.access_supply.run held "$d/held"
python -m scripts.astra.access_supply.analyse "$d/held" "$d"
diff docs/research/access_supply/maps.csv "$d/maps.csv"
diff docs/research/access_supply/effects.csv "$d/effects.csv"
python -m pytest -q scripts/astra/{machines,site_access,unilateral,access_time,access_supply}
```

A fresh replay of all eight arms on map 920100 reproduced the checkpoint byte for byte.
