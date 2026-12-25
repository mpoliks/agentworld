# A shared mark that stopped duplicate deliveries

**Scripted simulations — no LLM decisions.** Prospective exploratory [protocol 3edb5be](../../plans/h6_invention.md) · [Code c5655ef](../../../scripts/astra/invention/run.py) · [Estimates](effects.csv)

**One population assembled a working completion signal.** In history 923186, a worker tried to supply the project while the common board was blank. A successful delivery set the board to one. A failed transfer left it blank. A later worker seeing one did nothing. By generation 43, 15 of 24 carried rules with this behaviour. By generation 160, 21 did.

This example was selected for its large effect after observing the results. It illustrates the mechanism. Across all histories the stronger pattern was that team rewards helped a useful rule spread once it appeared. Individual rewards gave much weaker evidence. A board that resets after six shifts is a short-lived convention. It establishes neither a lasting ledger nor an autonomous accounting profession.

## How frequently did the rule appear?

[Post-hoc trace](trace.csv) of 128 matched histories per condition. A marker must read the board, attempt on zero only, set a one on successful delivery, leave zero after failure and preserve a one. We count functionally equivalent tables. This narrow definition excludes message relays and other useful rules.

| Rule copying | Ever in one or more participants | Present at generation 160 | Strict majority at 160 |
|---|---:|---:|---:|
| Higher individual earnings |5|3|0|
| Higher team earnings |28|17|13|
| Random copying |36|3|0|

Random copying produced the pattern at least once in more histories than team selection did. It seldom retained it. The team comparison concerns propagation and retention as well as discovery. In 923186 the first equivalent rule appeared at generation 26. The exact five numbers used as a positive control in the unit test appeared only at generation 146, through a mutation of an already functional rule. Tests never seed the search. All populations started with [0,3,0,0,0].

## Do the records do useful work?

At generation 160 we replayed identical projects with the same programs, suppressing access to bits written by other people while preserving access to one's own bits. A positive difference means other people's information improved mean team output net of inputs and information costs.

| Selection | Projects productive | Mean net output | Benefit of reading others [95% interval] | Positive / tied / negative histories |
|---|---:|---:|---:|---:|
| Individual |28.70%|1.213|+0.054 [0.007, 0.102]|12 / 110 / 6|
| Team |88.37%|3.254|+0.464 [0.319, 0.610]|59 / 62 / 7|
| Team, tenfold information cost |86.67%|2.638|+0.0002 [−0.0018, 0.0023]|6 / 111 / 11|
| Random copying |77.21%|2.216|+0.022 [0.008, 0.037]|44 / 64 / 20|
| Unchanged starting rule |99.98%|1.502|0 observed|0 / 128 / 0|

The individual contrast clears the planned lower-bound rule, but the median is zero, 110 histories tied, and only five showed benefits at both generations 120 and 160. The t interval is approximate for such a skewed distribution. Under team selection 28 showed benefits at both checkpoints. The unchanged rule nearly always produces a batch but wastes inputs. Individual selection underperformed even this starting rule by 0.289 [0.155, 0.423]. Avoiding personal costs can undermine production. This comparison does not establish a motive.

**Could they manage without shared channels?** Training from the beginning with cross-person channels muted reduced team-selected net output by 0.345 [0.238, 0.451]. The analogous individual difference was +0.065 [−0.024, 0.155] in favour of full access. The restricted arm still allows futile paid writes. The interventions hold code fixed at evaluation or restrict training throughout. Neither measures recovery through subsequent relearning. Suppressing board reads alone cost 0.452 under team selection and suppressing inbox reads cost 0.258. They need not add because actions and later messages change.

**Fresh projects, same populations.** The [additional check](holdout.csv) replayed training, then evaluated 2,304 new projects per history and condition. The individual benefit was 0.058. Its difference from random copying was +0.040 [−0.011, 0.090]. The team benefit was 0.467 and its difference from random copying was +0.449 [0.302, 0.596]. Removing the largest original effect left mean benefits of 0.044 and 0.449 respectively. In the selected team example suppressing others' bits reduced net output by 2.784 originally and 2.755 on new projects. These checks are descriptive and add no independent histories.

## What was supplied?

The experiment specifies a one-batch production bottleneck, three workers, two shifts each, a 75% delivery probability and three storage channels. A batch produces six units, split equally. A delivered input costs one, with no further production from subsequent deliveries. Each read of a storage channel and each enabled write costs 0.02 in the standard case. The lack of a visible activation flag gives coordination a possible use. The provision of a shared board removes the problem of building infrastructure. No service menu, payment acknowledgement, named accounting action, group memory across projects or explicit reward for recordkeeping is included.

A rule contains source, action bits, destination, output bits and write-enable bits. Source and destination codes 0–3 mean none, private, next-shift inbox and board. Read bit b selects action bit b. Index 2b plus the successful-delivery flag selects output and write-enable bits. There are 16,384 possible rules. The search copies whole rules from a uniformly sampled peer with strictly higher score, then changes one field with 15% probability, possibly to the same value. Team scoring uses equal shares of total team net output. These are imposed evolutionary updates. Actors do not reason about institutions, communicate code deliberately or choose the scoring system.

128 histories, seven matched conditions, 160 generations, 24 people each. Six population partitions per generation, eight projects per partition. Four evaluations each use 24 fresh partitions. The history is the unit for paired t intervals. Only the individual generation-160 cross-person effect was primary. [First history](representative.csv) · [First history rules](rules.json) · [Largest examples](examples.json). Foreign read counts include access to an existing external entry even if the intervention returns zero. Foreign ones count delivered one bits. CSV differences subtract the muted or separately trained condition from intact.

## Reproduce

Development 923000–1, held 923100–923227. Additional draws use the same history seed paired with 1. The main run took about 19 seconds. An independent scalar implementation checked all six read interventions. Tests also check the completion rule on all 256 output and enable table combinations for the given source, destination and action.

```sh
d=$(mktemp -d)
python -m pytest -q scripts/astra/{invention,accounting,settlement,records}
python -m scripts.astra.invention.run dev "$d/dev"
python -m scripts.astra.invention.run held "$d/raw"
python -m scripts.astra.invention.analyse "$d/raw" "$d"
python -m scripts.astra.invention.check "$d/raw" "$d"
python -m scripts.astra.invention.trace "$d/trace.csv"
for f in effects.csv representative.csv rules.json examples.json holdout.csv trace.csv; do diff "$d/$f" "docs/research/invention/$f"; done
```

A second full run reproduced effects.csv, representative.csv and rules.json byte for byte.
