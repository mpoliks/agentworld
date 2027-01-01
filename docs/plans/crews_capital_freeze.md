# Crews 1650 | Why energy stayed in machines

Exploratory audit of one published 30-day model history at `d993fff`. The 51
participants, including one birth, share the same world. Repeated decisions
are not independent replications. No new inference.

## Three different uses of a store

The final stock was **199.80 energy**. Calling it all stranded overstates the
evidence. The three largest stores held 170.25 combined. None recorded a lock.

| Machine | Final energy | Energy withdrawn in 30 days | Interpretation |
| --- | ---: | ---: | --- |
| Rand's pump #17 | 73.75 | 17.52 in 35 events | Active shared supply. Four others took 9.07 in 25 events on days 24–30 alone. |
| Cavo's mill #3 | 53.99 | 0 | Cavo was never awake within two tiles on the morning snapshots after construction. Bent, Jost and Mond were each observed in reach. |
| Hode's furnace #5 | 42.51 | 0 | Hode was awake within two tiles on 20 mornings and transferred 27.70 into the machine over 22 events. |

Morning means snapshots 2–30 with a positive machine balance. Distance is
the maximum coordinate difference. Morning 31 gives final stocks only.
A snapshot cannot establish who saw what during a decision. A machine may
need energy for its own operation. No estimate here values all stocks as freely
disposable surplus.

On morning 12 Hode was standing on the furnace with 0.58 energy and the
machine held 36.31. On morning 19 Hode had zero at (17,12) with 41.98 in
the furnace at (15,10). Boro, Yest and Elko gave Hode 1.00 combined that
day. All three of Hode's recorded failed `take` actions in the entire history
targeted “ground”. No refusal identifies the furnace. This is strong evidence
against a failed direct withdrawal at #5 explaining the pattern. It leaves open
precautionary storage, misunderstanding of the store, or a failure to act on
visible information.

The published history has no exact rendered prompts. In the historical
`fa57d7f` version of `crews.py`, `report` lists position, holdings, orders and
lock status. `reports` truncates the machine list, and the general `take`
rule puts the source in a field named `to`. The syntax and the balance are
separated. We cannot establish what Hode received or prove why they acted.
For a future randomized test, show the same factual fields on every machine
row, e.g. “program 5 | store energy 41.98 | distance 2 | unlocked”, alongside
a uniform field legend for both transfer directions. Give no recommended
action. Test transfer comprehension on unused examples first.

## GPT-OSS 120B

414 refusals in 1,382 looks. This is a count per look, not a probability of a
failed action. One look can include several actions. Hode accounted for 100,
and individual counts ranged from 8 to 100. Each refusal is assigned once
by its recorded reason. These are proximate failures, not inferred motives.

| Reason family | Events |
| --- | ---: |
| Insufficient inventory for transfer | 84 |
| No energy left | 77 |
| Unknown target | 56 |
| Outside reach or hearing | 53 |
| Transfer permission exhausted or absent | 39 |
| Ground or unspecified source for take | 36 |
| Nothing to gather | 25 |
| Missing or invalid destination | 11 |
| Unknown item | 11 |
| Nonpositive units | 7 |
| Time exhausted | 7 |
| Order step syntax | 3 |
| Nothing to pick up | 2 |
| Machine cannot think | 2 |
| Missing machine name | 1 |

Of 148 rejected gives, 81 lacked stock and 47 failed on distance. Of 125
rejected takes, 39 named unknown targets, 39 failed on permission and 36
triggered the machine-versus-ground warning. The ground diagnostic changed
during this history. A literal “ground” could previously produce an unknown
target error. Preserve original messages when comparing windows.

There were 249 accepted nonempty orders and only three refused orders.
A general orders parser repair is unlikely to address most failures. Before
changing the roster, test named source, distance and current balance
comprehension with fresh cases, then compare refusals per attempted transfer
among agents facing comparable resource conditions. Do not equate retries
after exhaustion with a model's intrinsic inability.

## Inkling 2 Mini

**Zero accepted nonempty orders, zero refused orders.** The single logged
order was Sorn on day 7, targeting self with empty normalized steps.
`do_orders` records this as clearing orders. The original string cannot be
recovered. All 15 seats gathered manually, with 962 manual gather events
across 1,659 looks and no logged activity marked `by_orders`. A history of
early order refusals cannot explain this. Non-use is observed, understanding
is unmeasured. Test execution of a neutral repeated task and spontaneous
delegation separately. Acceptance alone is insufficient given the known
first-order execution bug through day 20.

## Reproduction

From the repository root with the script installed under `scripts/swarm/native/`:

```sh
git show d993fff:outputs/native/whole/crews-bare-free-live-shared-1650.json | python3 -B scripts/swarm/native/crews_freeze.py /dev/stdin --exact
```

The Python standard-library script checks the published Git blob ID and
prints all 104 distinct action/reason combinations with counts, including
the original engine reasons, plus morning series and transfer diagnostics.
It ignores books, conversations and reply caches. The 30-day fall in
investment and the thinking share alone do not identify a causal link.

## Scripted simulations — no LLM decisions

**What changes if thinking uses less energy?** Exploratory sensitivity check for issue #53 on the locked Crews rules at `d993fff74894a1ed7ddbe8cb5560f5750ac2ba43`. This reuses the 16 previously studied maps 5101–5116, with the same six potential machine operators on each map across fees. The other 44 participants gather energy by hand. Each world runs for 30 days. The unit of comparison is the matched map (16 pairs per contrast, 48 trajectories overall).

The standard `crews_check.play` arm called `crew` runs unchanged except for its in-memory value of `THINK`. Once each morning an awake participant holding **more** than the fee pays it. Otherwise they skip the charge and still act. All arms use the benchmark's scripted engineer, a fixed effectiveness of 0.6 for supported tasks. The simulation checks material and energy conservation at the end of each run. Observations read completed event logs without inserting events.

| Fee factor | Daily E | Thinking share | Days 1–10 | Days 11–20 | Days 21–30 | Days 11–30 | Late change vs 1× (95% interval) | Awake at close |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1× | 0.75 | 36.4% | 192.42 | 186.31 | 109.73 | 296.04 | reference | 99.75% |
| 0.6× | 0.45 | 25.6% | 192.42 | 186.31 | 109.73 | 296.04 | +0.00 [0.00, 0.00] | 100.0% |
| 0.4× | 0.30 | 18.6% | 192.42 | 186.31 | 109.73 | 296.04 | +0.00 [0.00, 0.00] | 100.0% |

Gross matter built includes additions and repairs. Each build contributes its recorded units divided by 100. The late outcome sums days 11–30. Machine counts cover all standing machines, including those present initially. Thinking share is the mean across worlds of energy debited for thinking divided by total energy spent. Awake share uses all 50 founders as denominator. Paired differences subtract the same map at full fee. An interval from a paired t calculation describes between-map variation only. With every difference identical, it degenerates to a point and gives no assurance about untested worlds.

**Cutting the fee by 60% changed gross construction by exactly zero on every matched map in every ten-day window.** Days 21–30 saw less construction than days 1–10 on all 16 maps, with a 43% decline in the mean across maps. The average standing fleet went from 30.00 to 41.44 to 42.19 at days 10, 20 and 30 under every fee. The intervention did change outcomes beyond energy accounting. Map 5103 closed with 48 of 50 awake at the full fee and all 50 awake at either discount. The other 15 maps closed with all 50 awake in every arm.

**Why this matters for map 1650.** The live world charges per answer in proportion to adjusted tokens relative to the model's usual usage, capped by available energy (`live.py`, function `take` inside the daily loop). Its 45% thinking share is an observed outcome. The scripted 0.75 E daily fee does not target that share. Scripted owners follow fixed stock and energy thresholds, with up to eight ordinary machines under direct management plus a possible deep pump and porters. The script has no strategic trade or lending. Slowing construction is compatible with owners reaching their target fleet and switching to maintenance. This check cannot identify the cause of the slowdown in a live economy. Keep the 1751–1753 rules fixed. In a separate future study, distinguish new installations from repairs, measure unused building opportunities subject to energy and materials, and vary the per-token energy charge across paired live worlds.

To reproduce from the repository root with this companion script and the pinned engine, use Python 3.12. Run `PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B -m scripts.swarm.native.crews_thinking`. Each of the first 48 JSON lines describes one world. The final line contains group means and paired differences [mean, lower 95%, upper 95%]. No model calls are required.

## Scorecard audit and replication caveats

Crews revision 3 flags windmill 31 as a candidate. Vint and Rook drew
4.18 and 4.14 respectively. Machines 23 and 27 also show balanced
withdrawals but fail the material contribution screen. Equal draws alone
cannot establish that the users own shares. The transfer match uses the
earliest unconsumed incoming lots of the same good up to three days before
construction. It cannot track transformed goods or distinguish purchases
from equity contributions. Machine 15 has six builders and a positive
growth rating. A rating establishes capability. Measuring additional clay
actually harvested requires a separate counterfactual.

The published mean energy column appears to divide final stocks by all
seats. Restricting the denominator to living participants changes Qwen
from 10.20 to 11.22, Inkling from 7.16 to 8.95, GPT-OSS from 1.54 to
1.70 and Gemma from 0.93 to 1.24. Keep survival and survivor energy separate.
Model comparisons here mix participants, locations and opportunities.

The reference world recorded 28, 27 and 26 refusals on days 1–3. None of
its 28 overlapping three-day windows met the new requirement of fewer
than 25 refusals every day. These windows are dependent. Keep that gate
unchanged for 1751. A failure limits replication and does not by itself
identify a software defect. Also report refusals per look and by cause.
The [48 scripted summaries](../../outputs/native/crews_thinking_5101_5116.jsonl)
contain no live decisions.
