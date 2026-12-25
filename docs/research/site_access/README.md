# What did the machine grants do?

**Scripted simulations — no LLM decisions.** [Protocol](../../plans/h6_machine_access.md) frozen at cd3b37a. [Experiment](../../../scripts/astra/site_access/run.py) at b3d12e8. Follow-up to the [randomized grants](../h6_machines/README.md), independent of the operator's Deep Physics workshop.

**Production accounted for the largest increase in recipients' mean lifespan. Restricting construction widened their advantage mainly by shortening other people's lives.** When grants produced, blocking sites changed recipients' mean life by −0.76 days (95% interval −2.16 to +0.64), peers' by −16.07 (−17.41 to −14.73), and whole-population mean life by −8.41 (−9.32 to −7.51). Recipients nevertheless got more energy and were more likely to live through the last night under blocking. The answer depends on the outcome.

## Comparison

24 fresh maps, 24 people each, 120 days. On each map twelve people randomly receive a finished digger each. We repeat with assignments reversed, so each person is observed in each role. Four paired settings and one no-grant baseline give 216 games. Uncertainty uses 24 independent maps. We count mornings alive, including sleep, capped at 120. The survival flag uses the transition after night 120.

| Grant / builder rule | Recipients, days | Peers, days | Gap | All, days | Recipients / peers alive at end |
|---|---:|---:|---:|---:|---:|
| No grants | — | — | — |92.85|36.46% overall|
| Idle / open (IO) |91.18|92.05|−0.87|91.61|35.59% / 35.59%|
| Idle / blocked (IB) |75.60|80.48|−4.88|78.04|21.35% / 28.12%|
| Productive / open (PO) |114.00|82.76|31.24|98.38|73.78% / 8.85%|
| Productive / blocked (PB) |113.24|66.69|46.55|89.96|82.81% / 0%|

Against no grant, productive machines with open construction improved average life by 5.53 days (4.22 to 6.84). With blocking, average life fell by 2.88 days (−4.43 to −1.33). Even in the open arm, peers lost 10.09 days relative to no grant. Removing the siting constraint still leaves finite deposits and competition.

## Where the gap came from

Start from idle grants with open sites. The first three rows add up to the change to productive, blocked grants before rounding. This decomposition depends on the reference corner. The last row gives the direct effect of blocking while machines produce.

| Contrast | Recipients | Peers | Gap (approx. 95% interval) | Population |
|---|---:|---:|---:|---:|
| Production with access, PO−IO |+22.82|−9.29|+32.11 (28.96 to 35.25)|+6.77|
| Blocking idle sites, IB−IO |−15.58|−11.57|−4.01 (−7.10 to −0.91)|−13.57|
| Interaction, (PB−PO)−(IB−IO) |+14.82|−4.50|+19.31 (15.26 to 23.36)|+5.16|
| Blocking productive sites, PB−PO |−0.76|−16.07|+15.31 (13.26 to 17.36)|−8.41|

Add the −0.87-day IO gap to recover PB. All three decomposition terms clear the predeclared gap benchmark (absolute estimate ≥3 days and interval excluding zero). Blocking productive sites widened the gap on 24/24 maps. The positive interaction means production cushioned recipients against the cost of blocking while peers lost more. It does not imply blocking improved recipients' mean survival.

## Timing and material flows

![Survival by assignment and construction rule](survival.png)

The post hoc curves explain the difference between average days and last-night survival. On morning 90, 529 of 576 recipient observations were alive with open sites and 510 with blocked sites. After night 120 the counts were 425 and 477. Blocking raised recipient end survival by 9.03 percentage points (4.81 to 13.25) while reducing peer end survival by 8.85 points (6.38 to 11.33). The last-night population shares were nearly identical despite different lifespans. Each observation is a person in a matched simulation.

With productive grants, blocking raised mean grant receipts from 85.54 to 137.50 per recipient. The share of peers placing a program fell from 44.96% to zero. Grant diggers extracted 1,994.55 deep energy per game under blocking and 1,168.57 under open construction. New diggers extracted 0 and 940.05 respectively. Total gross energy including hand and surface extraction fell by 86.10 per game under blocking. Expenditure also fell as behavior and survival changed. Gross extraction, grant receipts, and survival measure different outcomes.

## Scope and reproducibility

Blocking is the original builder's decision to avoid occupied sites. The engine allows more than one installation. In open arms only the initial grant is ignored for the vacancy test. A second installation still requires travel, materials and enough remaining deep energy. Any builder may place it. There are no strategic decisions to exclude rivals. Idle grants retain run costs and the builder maintenance policy. Turning on gathering also changes replenishment, wear, payouts and depletion. All initial grants are externally supplied. The study does not value acquisition costs, prove a welfare optimum or identify a general law of ownership.

Same initial maps and assignments, with later random draws allowed to diverge. [Map means](maps.json) and [full estimates](estimates.json) use R for recipients, U for peers, W for the population and G for R−U. The baseline uses the same unassigned roster in both columns. Arrays give mean, paired map SE, normal 95% bounds, positive count and zero count. Intervals describe Monte Carlo uncertainty without multiple-testing adjustment.

The two development maps reproduced prior solo and no-grant logic. Tests check the single builder change by syntax tree, role reversal and interaction arithmetic. The verifier independently recounts map means and replays the first held-out map byte for byte. Run with assertions enabled in a new directory. Resume only from checkpoints produced with the same version and design.

```bash
D=$(mktemp -d)
python -m pytest -q scripts/astra/site_access scripts/astra/machines
python -m scripts.astra.site_access.run dev "$D/dev"
python -m scripts.astra.site_access.run held "$D/held"
python -m scripts.astra.site_access.analyse "$D/held" "$D/results"
python -m scripts.astra.site_access.verify "$D/held"
python -m scripts.astra.site_access.timing "$D/held" "$D/survival.png"
cmp "$D/results/estimates.json" docs/research/site_access/estimates.json
```
