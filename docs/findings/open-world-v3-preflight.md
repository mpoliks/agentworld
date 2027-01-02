# Open World v3 preflight · 2 January 2027

**Scripted simulations — no LLM decisions.** Engineering fixtures only. [Issue 57](https://github.com/mpoliks/agentworld/issues/57) requested 6ded1f2. Checkout 6788969 carries the same Open World engine and original Open World tests. No changes to the engine or published worlds.

## Linux

Disposable Linux arm64 container, Python 3.13, pytest 9.0.3, one CPU, 850 MiB, PID limit 128, networking off, source copied in, no host mounts or API keys. Repository namespace settings as in scripts/in_docker.sh. Original suite 40 passed, one failed, zero skipped in 172.07 seconds. Both the stand-in resumption and the two program tasks ran. The only failure was the elapsed-time assertion below. It passed on a targeted repeat. The subsequent complete suite including four new tests passed 45/45, zero skipped, in 176.49 seconds. The performance limit remains unchanged. This host cannot guarantee it under varying load.

```text
engine/tests/test_native_open_world.py:231: in test_150_agent_continental_multi_day_conservation_and_speed
    assert elapsed < 10.0, f"150-agent 5-day tick took {elapsed:.2f}s"
E   AssertionError: 150-agent 5-day tick took 15.41s
E   assert 15.409176111221313 < 10.0
```

The [real program tests](../../engine/tests/test_native_open_world_unshare.py) use the actual closed box. Two nights preserved a 12,000-character JSON ledger and executed 35 actions each. A 16,500-character update preserved the previous ledger and generated a warning. A vault withheld payment with one signature and returned the receipt with payment after two. A local drought and depth trigger sent 1 energy over six tiles, delivering 0.88. A mint checked the maker and inventory before pulling 3 energy under a remote allowance. The first fixture comparisons incorrectly ignored the nightly storage leak. The final assertions include the separately recorded leak and check conservation.

Three additional local tests passed, including a complete-grid reporting check. Two [dispatch boundary tests](../../engine/tests/test_native_ow3_boundaries.py) passed locally by reproducing limitations. The program action allowlist refuses direct scroll removal with `not done: remove: a program cannot "remove"`. A participant can retire the returned writing. The internal order helper do_step takes an extra argument. Sending “step” as a standalone action produces “unclear”. No uncaught engine traceback occurs in either case. The final grid excludes that internal helper from the verb list. A preliminary harness stopped on each of these cases. No regression thresholds were changed.

## Stress design and limits

Use Python with assertions enabled. Each size and map has two independently initialized OpenWorldGround instances with thinking scales 1 and 0.25, identical scripted requests and no billable thinking. This is a negative control for accidental differences. It cannot establish the behavioural effect of cheaper decisions. Every dawn including morning 61 checks conservation, all energy-site depths, surviving joint holders and matched states including sites, stores, chemistry, anomaly and relay states, drift, arrivals, people and event logs. These are exact object-value comparisons. The separate prospective protocol adds typed byte comparisons. Equal histories do not exercise unequal survival. See the [day-40 admission control](https://github.com/mpoliks/agentworld/issues/57#issuecomment-8302895923).

The day-one fixture moves five randomly selected participants together, supplies matter and energy through the accounting API and uses internal knowledge to exercise reactions. It includes a marked token, recursive chemistry, a co-signed posted writing, a program deposit and retrieval followed by retirement, wire transfers, a co-lock transfer and drop, forced death and merge. Shuffled malformed or unavailable targets probe rejection across verbs. Up to six random requests per day continue through day 60. Attempts do not imply successful execution of every verb. These stress histories are unsuitable for inferring natural cooperation, mortality, or productive demand.

## Reproduction

In a clean checkout with development dependencies, use the repository's Linux container workflow for the first command. Keep credentials unset. The stress grid was run on macOS arm64 with a single worker. Use a fresh output directory for each revision. Resume by repeating the same command against that directory. Checkpoints are atomic at the completed map-size pair level.

```sh
python -B -m pytest -q -rs --tb=short engine/tests/test_native_open_world*.py
python -B -m pytest -q engine/tests/test_native_ow3_boundaries.py
python -B -m scripts.swarm.native.open_world_stress .agentworld/stress-v3
python -B -m scripts.swarm.native.open_world_stress_summary .agentworld/stress-v3 .agentworld/summary.json
```

## Early access to deep energy

At each dawn average depth over deep sites, then average the site means equally across maps. The blocked fraction counts sites whose depth exceeds a hypothetical machine's reach. In shared.py the depth is 12 × (1 − remaining stock / capacity), and reach is machine body mass divided by 24 material units, capped at 10. Thus a 48-unit machine reaches 2. Equality permits lifting. The comparison holds body size fixed and ignores salt, efficiency, permission, travel and energy for operation. It measures mechanical eligibility, not failed attempts, energy yield or welfare. The first week includes dawns 1–7. Within-map sites and days are dependent. Standard errors use the 16 map means, with no replication credit for the second arm.

**All 32 map-size pairs completed.** Seeds 5401–5416 × two populations × two price labels × 60 days gave 3,840 simulated world-days. All 61 dawns per history passed the checks. Every pair also exercised recursive chemistry. No uncaught exceptions, unresolved joint holders, depth crashes or unclear replies in the final supported-action grid. Both drift events fired in every pair. Counting one arm per map, 87 seismic rifts occurred at 50 and 84 at 150. Every map had at least one. Sequential pair runtime summed to 71.9 and 408.7 seconds respectively. [Map summaries](open-world-v3-stress.json) store depth and blocked fractions in table column order. Counts and shocks use one arm to avoid double counting.

**Recommendation.** Keep the initial fill unchanged for the main comparison. A pump with reach 1.5 loses access for roughly two thirds of the first week, whereas one with reach 3 very rarely faces this constraint. The peak comes on day 3 in both sizes, then recedes. Test higher fill separately on scripted calibration maps with fixed locations and pump sizes, recording salt, failed attempts, energy delivered and stock drawn. Changing initial fill now would also alter the relative value of building a larger pump together. No causal fill comparison was run here.

### 50 founders

|Dawn|Mean depth|Blocked at reach 1|1.5|2|3|
|---:|---:|---:|---:|---:|---:|
|1|1.200|100.0%|0.0%|0.0%|0.0%|
|2|1.751|100.0%|100.0%|3.1%|0.0%|
|3|2.032|100.0%|100.0%|56.0%|0.0%|
|4|2.021|100.0%|100.0%|53.1%|2.2%|
|5|1.809|100.0%|95.0%|2.2%|2.2%|
|6|1.564|100.0%|67.7%|2.2%|0.0%|
|7|1.332|100.0%|4.5%|2.2%|0.0%|
|8|1.126|76.2%|2.2%|0.0%|0.0%|
|9|0.949|31.9%|0.0%|0.0%|0.0%|
|10|0.804|4.0%|0.0%|0.0%|0.0%|
|11|0.686|3.3%|0.0%|0.0%|0.0%|
|12|0.591|0.0%|0.0%|0.0%|0.0%|
|13|0.511|0.0%|0.0%|0.0%|0.0%|
|14|0.445|0.0%|0.0%|0.0%|0.0%|

First-week blocked fractions, mean ± Monte Carlo SE across 16 maps

- Reach 1 · 100.0% ± 0.0%
- Reach 1.5 · 66.7% ± 1.4%
- Reach 2 · 17.0% ± 2.8%
- Reach 3 · 0.6% ± 0.6%

### 150 founders

|Dawn|Mean depth|Blocked at reach 1|1.5|2|3|
|---:|---:|---:|---:|---:|---:|
|1|1.200|100.0%|0.0%|0.0%|0.0%|
|2|1.718|100.0%|99.4%|1.1%|0.0%|
|3|1.973|100.0%|99.9%|35.1%|0.0%|
|4|1.960|100.0%|99.4%|34.5%|0.0%|
|5|1.748|100.0%|92.0%|17.1%|0.0%|
|6|1.484|99.9%|38.5%|1.4%|0.0%|
|7|1.233|97.9%|4.7%|0.3%|0.0%|
|8|1.014|42.9%|1.4%|0.0%|0.0%|
|9|0.829|8.8%|0.3%|0.0%|0.0%|
|10|0.677|2.9%|0.0%|0.0%|0.0%|
|11|0.555|1.0%|0.0%|0.0%|0.0%|
|12|0.457|0.3%|0.0%|0.0%|0.0%|
|13|0.378|0.0%|0.0%|0.0%|0.0%|
|14|0.314|0.0%|0.0%|0.0%|0.0%|

First-week blocked fractions, mean ± Monte Carlo SE across 16 maps

- Reach 1 · 99.7% ± 0.1%
- Reach 1.5 · 62.0% ± 1.1%
- Reach 2 · 12.8% ± 2.8%
- Reach 3 · 0.0% ± 0.0%
