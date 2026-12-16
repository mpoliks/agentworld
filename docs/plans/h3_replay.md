# H3 · Which Paradise did the adversarial search beat?

Exploratory audit on a5d902b, Python 3.12.0, tensorbook extra on Apple arm64.
Run `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 .venv/bin/python -m scripts.astra.replay`
from a full clone. The script executes archived engine code at three historical revisions
in temporary directories, checks the saved point and prints [seed summaries](../../outputs/astra/h3/replay.json).
The historical checks use the current interpreter. They isolate code changes,
without attempting to reconstruct old environments.

## The comparator moved

At 600 human and 6,000 agent prototypes, 20,000 pairs per step and 30 steps,
the saved seed-0 candidate exactly reproduces EBI 150512.872150 and welfare
0.266219. Paradise welfare was 0.265439 at the artifact refresh (8b04aae) and
the parent of 464d06d. It became 0.411965 at 464d06d. That commit wrapped
Paradise in empirical defaults but explicitly excluded baroque_with_high_welfare.
The search constructor still builds its own plain candidate.

For Paradise at world seed 0 and original population seed 11, crossing the three
switches on current code gives the same values for geometric and Hawkes folding.

| Partner sampling | Gaussian | Correlated t |
|---|---:|---:|
| Well mixed | 0.265439 | 0.258926 |
| Sector blocks | 0.419599 | 0.411965 |

Local partner sampling accounts for most of this shift at this seed. The registered
scenario rounds the original 200-evaluation artifact (4ea919d) to four decimals.
The 1,000-evaluation refresh changed four parameters. The original seed-0 point
gives 0.277254, its rounded version 0.277258 and the registered world/population
seeds 99/106 give 0.284475. The test compares this last value with today's
empirical Paradise at seeds 0/11. Neither candidate clears that comparator as coded.
Both failing H3 tests gave identical assertion values on NumPy 2.3.5 and 2.4.4.

## Exploratory matched replay

Fix the saved point. For world seeds 1–16 give both sides population seed
world + 7, keeping each scenario's own capability distribution. Give both sides
either plain sampling, noise and folding or the same empirical topology settings.
Preserve the candidate's productive levers. Then change only its variance
absorption to zero. A hit requires EBI above 10 and welfare above Paradise.
Intervals resample paired seed differences 20,000 times (percentile 95%, RNG 20261216).

| Shared settings | Hits | Mean welfare difference [95% interval] | Absorption off, hits | Off, mean difference |
|---|---:|---:|---:|---:|
| Plain | 16/16 | +0.02219 [0.02109, 0.02326] | 0/16 | −0.15254 |
| Empirical | 16/16 | +0.05136 [0.04699, 0.05556] | 0/16 | −0.24210 |

Every ablated candidate still clears the EBI threshold. Productive folding
credits a stipulated real benefit from absorbed variance. This mechanism
determines the sign here. The search selected an extreme point and the two
settings reuse seeds. These intervals describe simulation noise conditional
on that point. They cannot establish that actual intermediaries create welfare.

Keep the historical replay and a contemporary matched comparison as separate
checks. A future confirmatory design should fix the reference, use held-out
seeds, sweep the absorption threshold and compare with a no-benefit placebo.
Existing thresholds, scenario definitions and evidence remain unchanged.
