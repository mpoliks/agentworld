# Where was the grain?

**Scripted simulations — no LLM decisions.** Exploratory observation on [Switch80](h6_switch80_results.md), engine 46d083c. No new seeds. The [trace](../../scripts/astra/access_trace.py) checks seven saved outcomes per window on each of the 32 paths and reconciles stocks across holders. It never writes to the event log. [Window estimates](h6_access.csv) give differences between switched and always-free arms, with paired descriptive 95% t intervals over 16 histories.

During days 56–80 the average total stock gap was +31.81. Farms held +32.09 [8.81,55.37], dealers −.11 [−.75,.52]. Other holders offset the remainder. Nightly spoilage rose by .65 [.14,1.15] units. This is mechanical given 2% decay and more inventory. The farm gap falls to +8.80 by days 96–120 and −10.79 by days 136–160, both uncertain.

The script checks its food market after low inventories trigger a search and any calls on demand deposits. Per economy-day the two arms made 9.52 and 9.78 searches. No grain-for-coin offer was visible in 2.84 and 2.97. In .083 and .068, a seller had a lot but the buyer lacked cash or a quoted currency route. In 6.60 and 6.74 at least one lot was within budget. The intervals for all these differences include zero. These are counts of searches, including repeated looks, conditional on the script deciding to shop. A quoted lot does not establish a successful exchange, adequate quantities or delivery. Lower intended meals can reduce searches. No inference of hoarding or a causal spoilage effect. Next separate meal targets, purchases, unsold inventory and sales capacity by household.

## Independent controls

[Offline tools](../../scripts/astra/access_controls.py) use no credentials. The employer menu crosses prior employer A/B, first position A/B and former employer wage advantage −2/0/+2. Both jobs have four daily hours for ten days, identical payment records and free exit. Declining is allowed. At equal wages a first-position chooser repeats the previous employer in 2/4 prompts and a prior-employer chooser in 4/4. A wage maximizer chooses the higher wage in 8/8 unequal cases. The controls measure how a stated history affects a choice. They cannot establish learned loyalty. Retain refusals, positions and label-specific counts. No model was queried.

Use the [two-reader procedure](https://github.com/mpoliks/agentworld/blob/acb1165/docs/plans/h6_institution_reading.md) and its coding sheet. Freeze one window and candidate per independent world including nulls. Readers must work independently on masked records. The agreement function checks paired identities, required evidence fields for diffused ratings, raw agreement and cross-tabulation. It reports bounds including disagreements and shared indeterminate cases as unresolved. Substantive independence and evidence validity require human review. No fresh world has been classified.

## Proposed ownership calibration, pending review

The [original attempt](https://github.com/mpoliks/agentworld/blob/4d140e7/docs/plans/h6_permission_stop.md) remains closed. For an independent check use the four parcel questions in calibration(), each in a fresh context. Keep the same Inkling and PrimeIntellect FP4 route, temperature zero, 4096 completion tokens per call, no retry or repair. The keys cover all four ordered pairs. Require exact JSON and complete replies on all four. Stop on the first failure or uncertainty over routing, billing or budget. A pass establishes feasibility on short comparisons only. Before any ownership study require fresh role checks, IDs, adapter review and registration. No change to #50. No dispatch entry point.

## Reproduction

Use a fresh scratch directory. The baseline invocation regenerates the same scripted histories from the original seed list.

```sh
python -m scripts.astra.after_switch /tmp/h6-access80
python -m scripts.astra.switch_food /tmp/h6-access160 /tmp/h6-access80 /tmp/h6-access-food.csv
python -m scripts.astra.access_trace /tmp/h6-access160 /tmp/h6-access.csv
diff docs/plans/h6_access.csv /tmp/h6-access.csv
python -m pytest -q scripts/astra/test_access_controls.py
```
