# Does an owner benefit from closing one site?

**Scripted simulations — no LLM decisions.** [Protocol b8313cf](../../plans/h6_unilateral_access.md) · [Simulator a45e2e2](../../../scripts/astra/unilateral/run.py) · [Map summaries](maps.csv) · [All contrasts](effects.csv)

**An owner received more energy on 42 of 48 maps when other sites stayed open. Only seven of those 42 gains came with extra days of life within the study.** The primary estimate was +1.94 days (paired 95% interval −2.00 to +5.88). Private lifespan benefit remains unresolved. The scripts had no authority to choose exclusion.

## From blanket rules to a single site

The [previous comparison](../site_access/README.md) changed every site together. Here 12 of 24 people receive working diggers on each of 48 new maps. We take the first shuffled recipient at the first shuffled deep site. Four games per map hold the starting location, machine, population and assignment fixed. O lets builders ignore an initial grant when seeking space. B counts it as occupied. The first letter governs the focal site, the second all others. A new machine always counts. This rule binds the owner too. It changes targeting and travel even before construction. It confers no right to charge, evict or control movement. Production can respond.

| Change from closing one site | Others open, BO − OO | Others blocked, BB − OB |
|---|---:|---:|
| Owner days | +1.94 [−2.00, +5.88] | −0.06 [−6.01, +5.88] |
| Owner days higher / tied / lower | 7 / 39 / 2 | 8 / 33 / 7 |
| Owner alive after night 120 | 38 → 44 of 48 | 35 → 41 of 48 |
| Owner gross grant energy | +62.52 [48.22, 76.81] | +43.47 [24.27, 62.68] |
| New machine on focal site | 46 → 0 maps | 48 → 0 maps |
| Mean days, 11 other recipients | −0.19 | −0.48 |
| Mean days, 12 without grants | −1.55 [−3.05, −0.04] | −1.15 [−2.33, +0.03] |
| Mean days, all 24 | −0.78 [−1.61, +0.06] | −0.80 [−1.57, −0.03] |

Each interval uses 48 paired differences with t(47). Only the first cell is primary. Secondary summaries are descriptive, without multiplicity adjustment. The difference between backgrounds for owner days was −2.00 [−8.43, +4.43]. There is little precision to distinguish them. Signs in effects.csv describe numeric increases and decreases. Linear intervals can exceed the range of a binary outcome. A zero sample variance only describes these maps.

**Ceiling check, exploratory.** With other sites open, both arms reached 120 mornings on 38 maps. The last night can still change survival. Of 42 higher transfers, 35 coincided with tied days. Map 917144 gained 55 days and 917118 lost 49. Large offsetting changes coexist with many ties. The horizon limits what we can say about lifespan. Transfers omit maintenance, opportunity costs and any enforcement expense. Lower peer days cannot identify a motive.

## Separate hypothetical choice test

The [offline instrument](../../../scripts/astra/unilateral/choice.py) fixes the site and makes permission explicit. Allowing yields 100 days each. Denial independently changes own and neighbour days by −5, 0 or +5, with both letter orders for all nine pairs. These invented certain payoffs bear no claim to forecast the maps. A scripted own-days maximizer should deny in both orders when it gains and allow when it loses. Ties leave room for other criteria. Tests distinguish misread tables and actions from malformed replies.

Before model use, register fresh blocks, model and provider, comprehension gate, failure handling and order checks. Compare denial at fixed own return as neighbour return varies, and vice versa. Keep invalid and misread counts visible. A prompted choice under an explicit permission rule still cannot establish spontaneous exclusion. Separate follow-up work could extend the observation window on fresh maps to test censoring.

## Reproduce from repository root

Use fresh output directories. Two CPU workers, approximately 61 seconds for 192 held games on the original machine. Development checks compare both extremes to the preceding implementation and toggle the ineligible surface site. The builder test compares syntax trees. Each game audits material balances. No archived programs are evaluated.

```sh
d=$(mktemp -d)
python -m scripts.astra.unilateral.run dev "$d/dev"
python -m scripts.astra.unilateral.run held "$d/held"
python -m scripts.astra.unilateral.analyse "$d/held" "$d"
diff docs/research/unilateral/maps.csv "$d/maps.csv"
diff docs/research/unilateral/effects.csv "$d/effects.csv"
python -m scripts.astra.unilateral.choice
python -m pytest -q scripts/astra/{machines,site_access,unilateral}
```

A second run reproduced all 48 held checkpoint files byte for byte. This checks repeatability and adds zero independent observations.
