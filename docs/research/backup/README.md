# When does an old rule help its replacement?

**Scripted simulations — no LLM decisions.** [Original plan 652c8bb](../../plans/h6_backup.md) · [Follow-up b41402a](../../plans/h6_incumbent.md) · [Code](../../../scripts/astra/backup) · [Paired checks](checks.csv)

**A convention that once worked well became vulnerable when production changed.** In the fresh sample a single alternative reached majority use in 111 of 128 histories after universal assignment of the old rule, versus 35 with the evolved mix. With no introduced alternative, only five of those uniformly assigned populations produced a private-rule majority on their own. Finding an alternative and spreading one are distinct problems.

## Two independent samples

Each row reports a paired mean and a 98.33% t interval, using a Bonferroni correction across the three planned comparisons per sample. Each sample has 128 independent histories. Secondary and subgroup intervals are descriptive at 95%. Outputs are simulated units.

| Comparison | Original | Fresh repeat |
|---|---:|---:|
| Net value of backup after a board outage, cumulative per history |+227.92 [−50.06, 505.90]|+152.68 [−107.62, 412.97]|
| Change in reload benefit when two inputs become necessary, per project |−0.142 [−0.231, −0.053]|−0.066 [−0.152, 0.019]|
| Six introductions versus one under changed production, per project |+0.245 [0.192, 0.298]|+0.276 [0.223, 0.330]|

### 1. Paying for a backup

A separate snapshot preserves 16 archived rules and scores at generation 224. Saving costs 0.32, storing for 32 generations costs 10.24, and reloading costs 0.32. The outage prevents reading the work board in generations 225–256. The live archive continues to record winners. Reloading replaces its contents before induction at 257, leaving the people themselves unchanged. The gain sums 48 projects per generation over 257–320, minus 10.88.

Only 46 and 49 histories respectively made a positive return. Both medians were −10.88. Large gains in a minority pulled up the means. Where a strict majority already used the completion mark at 224, mean gross benefits were 1,440 and 1,367 (27 and 16 histories). Elsewhere they were −82 and −8. Previous reliance was observed, so this split is exploratory.

For gross gain G after an outage, storage breaks even at (G − 0.64)/512 per slot-generation. Point estimates are 0.465 and 0.318. If storage is always paid and reload happens only after a single outage with probability p, expected net payoff is p × (G − 0.32) − 10.56. Plugging in the means gives 4.43% and 6.47% as break-even probabilities. **These are unstable scenario calculations.** The primary intervals include zero even given an outage. No outage probability was measured. These equations assume unchanged production.

### 2. A backup can preserve obsolete instructions

At generation 225 we either keep the one-delivery requirement or permanently require two for the same batch. The difference in the two reload effects measures obsolescence. For generations 257–288 the original reload effect changed from +0.117 to −0.025 per project. The repeat changed from +0.059 to −0.007. The directional decline was smaller and inconclusive in the repeat. With an intact board in the original sample, an unnecessary reload changed output by −0.020 and −0.014 respectively. By 353–416 the original outage arms' reload effects were +0.010 and −0.017, both intervals spanning zero.

This is evidence to test the compatibility of historical records with current requirements. It does not establish that restoring a backup generally causes harm.

### 3. Replacement and resistance

The old rule marks a common board after the first successful delivery. The challenger remembers only its own delivery. When everybody follows the old rule, the team can supply at most one unit. With the new requirement, this guarantees failure for a homogeneous old-rule team. Homogeneous challenger teams can deliver up to three. In the first generation, introducing the challenger to all 24 improved mean net output by 2.029 under two-input production, but reduced it by 0.383 under the old requirement.

Under changed production six introductions outperformed one over generations 225–256 in 106 of 128 histories in each sample. In the original sample their advantage remained +0.114 [0.051, 0.177] in 353–416. The original advantage over 225–256 under unchanged production was smaller at +0.062. Introduction costs are excluded.

The [fresh test](repeat.csv) independently randomized the positions assigned the old board rule immediately before introducing the challenger. The assignments are nested and can overlap. Zero forced positions preserves the evolved population. Each cell below counts histories with a strict majority using a functionally equivalent private rule at least once during 225–256.

| Forced board positions before introduction | No challenger | One challenger | Six challengers |
|---|---:|---:|---:|
| 0 |15/128|35/128|102/128|
| 12 |15/128|63/128|120/128|
| 24 |5/128|111/128|123/128|

With one introduction, the all-assigned versus natural difference was **+59.38 percentage points [50.21, 68.54]**. Subtracting the same contrast without introduction gives +67.19 points. During 353–416 the private rule again reached a majority at least once in 86 versus 38 histories. Mean private-rule shares over that later window were 37.3% versus 16.9%. Crossing a threshold once does not mean indefinite dominance. The comparison changes uniformity and incumbent fitness together, so it cannot isolate a pure effect of concentration. Copying is rewarded by team output. These results do not demonstrate deliberate resistance, invention by a model or the optimal number of introductions.

## Reproduction and data

24 participants per economy, six randomly regrouped partitions per generation, two shifts per worker per project. The first 224 generations reproduce [the history design](../history/README.md) with team scoring and intergenerational training. A common past branches into 14 matched trajectories. Pairing holds fixed delivery opportunities, rotation, mutation and copying draws. The archive price in normal operation is already in net output. Snapshot charges are added only in the paid comparison. The critical change in project code is the required input count. All project-level and generation-level observations in a history are dependent.

[Original estimates](effects.csv) · [Original primary pairs](primary.csv) · [First history](path.csv) · [Repeat pairs](repeat.csv). Labels begin with the required deliveries, then up or down for board availability. Numeric suffixes count introductions. The repeat uses early and late windows, forced positions, challenger count and metric. Tests check original project parity, known rules and reproducibility across worker partitioning. The follow-up independently recomputes overlapping natural arms and checks every net output and private share against the repeated main runs. Seeds 926000–1 for development, 926100–926227 and 927100–927227 for the independent samples.

```sh
d=$(mktemp -d)
python -m pytest -q scripts/astra/{records,settlement,accounting,invention,history,backup}
python -m scripts.astra.backup.run dev "$d/dev"
python -m scripts.astra.backup.run held "$d/raw"
python -m scripts.astra.backup.analyse "$d/raw" "$d"
python -m scripts.astra.backup.repeat "$d/repeat.csv"
python -m scripts.astra.backup.report "$d"
for f in primary effects path repeat checks; do diff "docs/research/backup/$f.csv" "$d/$f.csv"; done
```
