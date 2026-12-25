# Who gets the extra days?

**Scripted simulations — no LLM decisions.** Prospective exploratory extension. [Plan f11c457](../../plans/h6_access_time.md) · [Runner 84dfa0a](../../../scripts/astra/access_time/run.py) · [Matched map summaries](maps.csv) · [Estimates](effects.csv)

**One recipient gained 121.02 days on average through night 480 when builders avoided that recipient's site. The other 23 people collectively lost 118.61 days.** The estimated change in population mean was +0.10 days per person (95% interval −0.68 to +0.88). There is substantial redistribution and uncertainty about the sign of the aggregate change. Exact conservation is neither assumed nor demonstrated.

## Why the first window missed this

The [earlier study](../unilateral/README.md) stopped at 120 nights. On fresh maps the same short window again leaves the effect unresolved. Following these same histories for longer exposes the difference. Of the 96 pairs, 67 reached the 120-day ceiling in both arms, 11 reached 240 together and none reached 480 together.

| Horizon | Focal days open | Focal days blocked | Paired difference [95% interval] | Focal alive after last night, open → blocked |
|---|---:|---:|---:|---:|
|120|116.14|117.33|+1.20 [−2.08, 4.48]|71 → 88|
|240|156.56|207.26|+50.70 [40.73, 60.67]|11 → 59|
|480|171.36|292.39|+121.02 [100.36, 141.68]|0 → 8|

**Primary outcome.** Count only days 121–480, assigning zero to earlier deaths. The difference was +119.82 days [99.66, 139.98], median +105.5, 84 gains, 6 ties and 6 losses. Both the late and full-window lower bounds clear zero. Over the whole period 87 gained, 2 tied and 7 lost, with effects from −114 to +334. Eight blocked focal recipients still lived after night 480, so these are restricted lifespans.

**Distribution.** The other eleven grantees lost 9.03 days each [−11.21, −6.86] and the twelve without grants lost 1.60 each [−3.06, −0.14]. These are role averages. Across maps the population mean increased in 48, tied in 4 and fell in 44. By night 480 all participants had died in 87 open and 88 blocked games. The focal gain offers little evidence for a lasting economy-wide improvement.

**Exploratory mechanism check.** The gross transfer difference was already +61.99 energy by night 120 and reached +68.78 by night 480. Of 88 maps with higher early transfers, 83 had more focal days after 120, three tied and two had fewer. Closing changes routes and competition as well as transfers. This association cannot establish how much of the gain energy storage caused. A useful next control would vary supply decline independently of access on new maps.

## Scope and reproduction

Two uninterrupted games on each of 96 independent maps 918100–918195. Same shuffled endowments, 12 finished diggers, 24 scripted builders, 11 deep grants. OO lets the first additional builder target each qualifying deep grant. BO counts just the first shuffled deep grant as occupied, including for its recipient. Both arms keep later placements occupied. The recipient has no legal ownership or exclusion action. The term owner in the protocol identifies the designated beneficiary. This study measures the consequence of a siting rule. The separate [permission proposal](https://github.com/mpoliks/agentworld/pull/50) asks about decisions.

The standard regrowth multiplier 0.991 raised to the day falls to about 34% by day 120 and 1.3% by day 480 before seasonal and local adjustments. Extending time also extends scarcity. Map starts are paired, subsequent actions and random draws can diverge. Death on morning d earns d−1 mornings, including sleep. Each interval uses the 96 map differences and t(95). Repeated landmarks provide no extra independent samples. Secondary intervals are descriptive.

Development seeds 918000–1 reproduced the earlier runner at 120. The main run took 162 seconds with two CPU workers. Run from repository root with the project environment. Use a fresh directory, reusing it only to resume the same revision.

```sh
d=$(mktemp -d)
python -m scripts.astra.access_time.run dev "$d/dev"
python -m scripts.astra.access_time.run held "$d/held"
python -m scripts.astra.access_time.analyse "$d/held" "$d"
diff docs/research/access_time/maps.csv "$d/maps.csv"
diff docs/research/access_time/effects.csv "$d/effects.csv"
python -m pytest -q scripts/astra/{machines,site_access,unilateral,access_time}
```

Replays of maps 918100, 918147 and 918195 matched the original files byte for byte and also passed the 120-day comparison. Independent arithmetic checks verified the population decomposition in all 576 summaries and paired means and standard errors in the effects file.
