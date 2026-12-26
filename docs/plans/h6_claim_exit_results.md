# What survives the exit of the pool?

**Scripted simulations — no LLM decisions.** Exploratory exact enumeration following the [design](h6_claim_exit.md) at 1272230. No inference, sampled seeds or Factory outcomes.

Eight producers can always return to safe production. Access to insurance can make a risky machine worth installing. Once installed, the machine can make insurance more valuable. Does that give the original insurer staying power?

**No producer retained the pool once direct group contracts were available.** The direct contract replicates the same distribution and saves .01 per task by assumption. Removing the pool then costs zero. Eliminating production risk at unchanged mean also eliminates all issuance. The original coordination problem must be distinguished from the underlying production risk.

## The importance of the comparison

At 20 follow-up tasks, each row covers 2,331 combinations of safe output and installation cost. P starts with access to the pool, B with bilateral contracts alone, F with direct group contracts. Loss means the difference in optimized certainty equivalents between retaining all options and removing all claims, conditional on the same initial stock.

| Risk aversion | Common shock probability | P benefits from sharing | P installs where B waits | P loses more than B | P loses less than F |
|---|---|---|---|---|---|
| 0 | either | 0 | 0 | 0 | 0 |
| 2 | 0 | 1454 | 63 | 60 | 200 |
| 2 | .5 | 551 | 0 | 0 | 40 |
| 4 | 0 | 1297 | 389 | 370 | 200 |
| 4 | .5 | 0 | 0 | 0 | 0 |

P never loses more than F. Direct contracting can itself encourage more installation. In the primary row the 3 installation differences without extra loss occur at zero installation cost. Free catch-up in stage B erases all history effects. These are counts on a chosen grid. They have no sampling interpretation.

## Following one producer

At s=.912, I=.02, independent output and risk aversion 2, P installs and B waits. Over the next 20 tasks P switches to direct sharing. Gross contractual flows fall from 38 to 16.625 per producer across equal windows even though risk sharing is unchanged. With all claims removed both revert to safe production.

| Initial access | Full menu CE | No claims CE | Loss in expected net output | Lifetime net output ending without claims |
|---|---|---|---|---|
| P | 18.47189 | 18.24 | .36 | 36.62 |
| B | 18.45189 | 18.24 | .34 | 36.48 |

The extra .02 loss measures an opportunity forgone. Both end with identical production and P still leads over both stages in material output and risk-adjusted value (36.49189 versus 36.48). There is no evidence here of a lasting impairment.

## Why the historical effect must fade per task

For the risky process with optimal settlement let x be the one-task certainty equivalent after fees. It equals −log E[exp(−rY)] / r for net payoff Y, using the mean at r=0. Independent dates and exponential utility make these values additive. Relative to safe production, an installed producer gains H max(0,x−s), an uninstalled one max(0,H(x−s)−I). Thus the inherited advantage is g(x)=min(I,H max(0,x−s)).

For full access U and no claims V, the extra loss equals (installed_P − installed_B) × (g(U) − g(V)). Both factors are nonnegative by menu inclusion. The total is bounded by I and the per-task amount by I/H. The script checks this identity across 69,930 parameter and horizon combinations. At 1,000 tasks the maximum extra loss per task is .0002 and the example gives .00002. This proof applies to risk-adjusted value. The material differences are computed separately.

Only one installed asset carries history. Unlimited re-entry at a fixed cost rules out growing barriers by construction. Symmetric joint choice bypasses bargaining and enforcement. The example deliberately targets a switch in investment. A stronger test would allow producers to build several complementary assets and compare replacement costs with a matched direct-contract history.

[Grid](h6_exit_data/grid.csv) · [Representative paths](h6_exit_data/paths.csv) · [Code](../../scripts/astra/claim_exit.py). Run from the repository root with a fresh output directory.

```sh
python -m scripts.astra.claim_exit /tmp/claim-exit-new
diff -r docs/plans/h6_exit_data /tmp/claim-exit-new
python -m pytest -q scripts/astra/test_claim_exit.py
```
