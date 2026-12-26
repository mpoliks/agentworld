# What survives the loss of a shared record?

**Scripted simulations — no LLM decisions.** [Original plan](../../plans/h6_history.md) frozen at c082393 with supplemental control fc5b7a5. [Fresh-history plan](../../plans/h6_history_repeat.md) frozen at 0af80a6. Separate exploratory results from two sets of 128 histories. No pooling with model studies.

**During routine turnover, an eight-generation archive showed no clear advantage over a current tutor. After a temporary failure of the work board, an older copy of the archive helped some economies recover.** The largest effects occurred where most participants had previously learned the same completion convention.

## Two different kinds of memory

Three people work six shifts at a time. A project needs only one successful delivery. Additional deliveries waste inputs. Workers can leave a one-bit mark telling later workers that the job is done. That board resets with each project. A separate archive stores executable rules for newcomers across generations. One can teach a rule even while the board it uses is unavailable.

Each history begins from the same unconditional attempt rule, with no supplied completion convention. The [original search](../invention/README.md) runs for 160 generations before branching. Each generation, 24 people complete 48 projects. Participants copy a better-scoring peer and sometimes change a field. In the main condition scores reflect team returns. After generation 160, six people are replaced every eight generations. The two schools each record the highest-scoring rule among 12 positions per generation. Newcomers use the highest recorded score across the two schools unless the condition specifies otherwise. Schools, storage, ranking and turnover are imposed. The learned rules vary.

## Routine turnover, generations 161–224

| Newcomer training | Mean net output per project |
|---|---:|
| No replacement |3.442|
| Initial rule only |3.273|
| Best current tutor |3.437|
| Best of two eight-generation archives |3.413|
| Own school's archive |3.415|
| Uniform draw from archived winners |3.427|

The primary archive minus tutor difference was **−0.024 [−0.071, +0.023]**. Archives won in 49 histories and lost in 79. Compared with initial rules, archives gained 0.140 [0.082, 0.198]. Compared with own-school inheritance, competition changed output by −0.002 [−0.052, +0.047]. The two candidates differed in code 74.4% of the time and had different action tables 34.8% of the time. This measures a potential conflict. The rules may read different inputs. Leadership changed 3.32 times on average across eight inductions.

A slot, write or lookup costs 0.02. Archive overhead was 0.00781 per project, against 0.00031 for tutoring. Before overhead, archives averaged 0.01655 less than tutoring. With other fees held fixed, the estimated break-even slot price is 0.02 + 48 × (−0.024046) / 16 = −0.0521. There is no positive break-even price at the point estimate. The interval includes a positive gross advantage. Scoring individual earnings from generation 161 instead of team outcomes reduced archived net output to 1.670. This changes both selection and the scores being archived.

## Interruptions and recovery

The outage lasts 32 generations (225–256). Work-board reads return zero while users still incur read costs. The archive keeps recording rules during a board failure. Archive outages stop affected reads and writes, including induction immediately after generation 256. Existing entries expire at the usual rate. The cost of teaching is allocated to the generation in which a cohort starts working.

| Failure minus uninterrupted comparison | During outage | First 32 generations after | Next 32 |
|---|---:|---:|---:|
| One school offline |+0.011|+0.012|−0.015|
| Both schools offline |−0.072|−0.055|−0.087|
| Work board offline |−0.502|−0.385|−0.326|

The first sample's [post-hoc extension](recovery.csv) found a board gap of −0.188 [−0.291, −0.085] in generations 561–640. The median was zero. This motivated a new sample and a split defined before seeing the second results.

## Fresh-history check

[Per-history effects](repeat.csv) · [Intervals and signs](repeat_summary.csv). In 128 new matched histories the late board gap was **−0.172 [−0.266, −0.077]**. The predeclared replication criterion was met. There were 46 losses, 61 ties within rounding tolerance and 21 gains. Both archives going offline yielded a late gap of −0.062 [−0.159, +0.036].

| Prior use of completion mark | Histories | During board outage | Late gap, 561–640 | Gain from reloading rules, 257–288 |
|---|---:|---:|---:|---:|
| Strict majority |26|−1.769|−0.654 [−0.886, −0.422]|+0.797 [+0.518, +1.076]|
| No strict majority |102|−0.114|−0.048 [−0.138, +0.041]|−0.007 [−0.043, +0.028]|

The split uses workers in generation 224. A qualifying rule attempts only on zero, records a successful delivery and preserves a one. This may miss other signalling systems. Prior adoption was observed, not randomized. The table cannot identify the effect of forcing adoption.

The reload experiment restores the archived rules and scores saved after generation 224 once, just before induction into 257. It leaves incumbents unchanged. Relative to letting the outage-era archive stand, it improved early recovery in 23 of 26 majority histories, tied in one and hurt in two. Overall the early gain was 0.156 [0.073, 0.239]. The backup is free in this diagnostic. This is a gross recovery effect, not a financial case for permanent backup.

**Interpretation.** Work-board access was restored long before the last measurement. A temporary outage can change which rules survive copying and which rules are taught. The reload comparison supports one transmission channel. Incumbents also change during the interruption. The study does not establish irreversible dependence, a permanent gap, or voluntary creation of a school. A useful next test would vary whether rules from an outage are allowed to replace a working archive, charging for backup and measuring the losses when an old rule becomes obsolete.

## Reproduction

[Code](../../../scripts/astra/history) · [Main estimates](effects.csv) · [Primary pairs](primary.csv) · [First history by generation](path.csv). Two CPU processes split the independent histories. Arms share projects, mutations, replacement positions and peer draws. Generation-level observations are averaged within each history. Intervals use paired t statistics on independent histories. Secondary and subgroup estimates are descriptive. The first run used seeds 924100–924227, the new sample 925100–925227. Extensions rechecked all overlapping net outputs against the original runs. Development seeds 924000–1. All affected arms matched before the intervention.

The path records archive status at the induction or maintenance step and production during the indicated generation. Storage is total archive overhead per project. Starts of school leadership are excluded from switch counts. A competing school's score may be old. Use fresh output directories.

```sh
d=$(mktemp -d)
python -m pytest -q scripts/astra/{records,settlement,accounting,invention,history}
python -m scripts.astra.history.run dev "$d/dev"
python -m scripts.astra.history.run held "$d/main"
python -m scripts.astra.history.analyse "$d/main" "$d"
python -m scripts.astra.history.extend "$d/main" "$d/recovery.csv"
python -m scripts.astra.history.repeat "$d/new" "$d/repeat.csv"
python -m scripts.astra.history.report "$d"
for f in effects path primary recovery repeat repeat_summary; do diff "$d/$f.csv" "docs/research/history/$f.csv"; done
```
