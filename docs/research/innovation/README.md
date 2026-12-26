# Who gets copied after a production shock?

**Scripted simulations — no LLM decisions.** Independent H6 CPU experiments. Keep separate from Factory and model results.

When each worker drew a peer independently, 124 of 128 economies adapted. When all workers saw one randomly chosen peer per generation, three adapted. A [prospective repeat](../../plans/h6_innovation_repeat.md) yielded 127 versus three. In both cases each worker saw one example and could refuse it. Sharing the draw across workers greatly reduced adaptation in this setting.

## What changed

Twenty-four workers initially stop delivering once someone marks a public board. Production now needs two deliveries. Keeping the original rule yields zero productive projects. Each generation, workers rotate through 48 three-person projects, each with six shifts. A completed project pays six units. Each delivery costs one and reading or writing costs 0.02. Workers copy a strictly better peer by team earnings and then attempt a random one-field rewrite with probability 0.15 in the main comparison. No replacement program enters from outside. The available instructions, search process, payoffs and shock are imposed.

A transition requires at least 75% productive projects and at least 0.25 more net units per project than always attempting delivery, in **each** of generations 161–176 and 177–192 averaged by block. The final population then faces 192 fresh projects without further learning. See the [original protocol](../../plans/h6_innovation.md).

## How much shared exposure matters

Fresh matched sample. Each generation we randomly form equal groups. Each group draws one example with replacement, including possible self draws. Distinct programs and copying are generation averages. Last column counts histories passing both training blocks and the fresh evaluation.

| Peer draws | Distinct programs | Copied | Late net | Transitions / 128 | Also pass fresh |
|---:|---:|---:|---:|---:|---:|
|1|6.98|43.5%|1.195|3|3|
|2|7.44|46.1%|1.795|35|28|
|4|8.18|46.7%|2.013|85|67|
|8|8.88|46.9%|2.195|118|104|
|12|9.45|47.0%|2.160|125|106|
|24|9.93|47.0%|2.233|127|115|

Independent minus shared transition rate was +96.875 percentage points. The planned paired 95% t interval was +93.1 to +100.6 points. The upper endpoint exceeds the feasible maximum because of the linear approximation. Of 128 pairs, 125 favored independent draws, one favored sharing and two tied. Intermediate comparisons are descriptive. Neither a universal threshold nor a general conclusion about central planning follows. Shared draws change the correlation of imitation and potentially the survival of complementary programs.

## Three parallel questions

Each column has 128 independent histories. Arms share randomness within history. Intervals use paired differences with a Bonferroni correction across the original three tests in each sample. The shared-peer comparison above was exploratory in the first sample and separately specified for the repeat.

| Outcome and contrast | Original estimate [interval] | Repeat [interval] |
|---|---:|---:|
|Private stopping rule by generation 64, eight initially equivalent variants minus one, percentage points|+9.4 [−2.2, 20.9]|−5.5 [−16.7, 5.7]|
|Net units per project across all generations, prize minus identical fee and risk|−0.103 [−0.205, −0.001]|−0.131 [−0.233, −0.029]|
|Late net units per project, team selection minus coin-flip copying|+0.843 [0.732, 0.955]|+0.841 [0.719, 0.963]|

1. Initial variety in unused instructions gave an inconclusive result that changed sign. The large peer effect concerns how examples circulate during learning.
2. With inherited, variable trial rates, the prize paid two units to experimenters above median gross earnings, financed by equal levy. It rewarded success even when a rewrite changed nothing. Late experimentation rose from 6.5% to 20.0% and from 6.4% to 18.5%. On repeat, extra direct trial costs explain 0.045 of the 0.131 net decline by accounting. The remainder reflects changes in operating performance. Other reward designs remain open.
3. Team selection beat neutral copying in 127 and 128 pairs respectively. Individual earnings selection produced zero transitions in both samples. In 102 and 100 successful histories respectively, a private stopping rule never held a majority. In 44 and 53 it never appeared. The measured transition admits multiple solutions.

## Is one successful program enough?

On repeat with independent draws, the final mixed workforce earned 2.231 units per fresh project. Filling all jobs with copies of one randomly chosen final worker's program earned 1.440 on average across all 24 choices. Even choosing the best of those populations after seeing outcomes averaged 2.164. This last small difference is descriptive. These tests hold projects fixed and allow no retraining. They do not identify which interactions account for the difference or establish that a mixed workforce is necessary.

The unchanged one-delivery control already works. Ignore transition comparisons for that row in the original files, which use the two-delivery baseline. Against the corrected one-delivery always-attempt baseline in the repeat, all 128 passed with a mean late advantage of 3.030. Passing can reflect retention when there is no shock.

## Reproduce from repository root

Use an empty temporary directory. Two CPU workers. The original held run took about 7 seconds and the expanded repeat took 14 seconds locally. Replaying both yielded byte-identical copies of all five CSVs.

```sh
export OPENBLAS_NUM_THREADS=1
d=$(mktemp -d)
python -m scripts.astra.innovation.run held "$d/raw"
python -m scripts.astra.innovation.analyse "$d/raw" "$d"
python -m scripts.astra.innovation.repeat "$d"
for f in effects histories path repeat repeat_summary; do
  cmp "$d/$f.csv" "docs/research/innovation/$f.csv" || exit 1
done
```

[Estimates](effects.csv), [history summaries](histories.csv), [first history](path.csv), [repeat histories](repeat.csv) and [repeat estimates](repeat_summary.csv). The central arm denotes one common draw. Only the first three rows in each estimates file use adjusted intervals. The first history is a generation-level trace. Raw arrays stay local.
