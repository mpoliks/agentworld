# Machines, access and collective rules

Independent checks for issue 44 on d1455f6. [Prospective plan](../../plans/h6_machines.md) at 4463730. The first two studies use only local scripted actions. The third reads an existing model history. No new model calls, operator runs, or changes to the engine.

## 1. Randomized grants · scripted simulations — no LLM decisions

**Being assigned a machine prolonged survival under this deployment. A large part of the observed gap came from losses to other participants.** Over 24 fresh maps, 24 people each, the same individuals appear in both halves of a randomized complementary assignment. Seven worlds per map give 168 trajectories. The unit of uncertainty is the map. Days lived count mornings alive, including sleep, to a ceiling of 120. End survival means alive after the last overnight transition. The operator's observational statistic used the recorded death day, one later than the final morning alive. Compare direction cautiously.

| Initial grant | Recipient days, mean (median) | Peers, mean (median) | Recipient / peer survival | Grant energy per recipient | Fraction reached |
|---|---:|---:|---:|---:|---:|
| None, all participants |92.93 (89)| — |37.5% overall|0| — |
| One each |112.68 (120)|66.56 (62)|82.8% / 0%|138.55|92.9%|
| Four share one |106.18 (120)|84.92 (81)|53.1% / 25.0%|38.25|95.8%|
| Four pool four |119.02 (120)|65.27 (62)|94.1% / 0%|147.89|100%|

All arms retain the original builder policy. A grant is a finished, externally funded digger with one registered maker, initially 15 stone, 15 fibre and one energy. Its fixed script attempts to distribute above a one-unit reserve when pre-work energy exceeds two. Pooled diggers attempt equal payments rounded down to hundredths to the four designated people. Distance, mortality and upkeep still apply. Reached means at least one successful energy transfer. Endogenous diggers retain the original script. Recipients are counted by assignment, including those receiving nothing. No enforceable property title was added.

| Paired difference | Days | Map SE | Approx. 95% interval | Positive maps |
|---|---:|---:|---:|---:|
| Solo recipient minus peer, primary |46.12|1.27|43.63 to 48.62|24/24|
| Shared minus solo, recipients |−6.50|0.79|−8.05 to −4.95|1/24|
| Pooled minus solo, recipients |6.34|0.81|4.76 to 7.92|24/24|
| Solo recipient minus no grant |19.75|1.20|17.41 to 22.10|24/24|
| Solo peer minus no grant |−26.37|0.81|−27.95 to −24.78|0/24|

The sharing result reverses with machine count held fixed. Four pooling four keeps initial bodies, sites and maker assignments identical to solo and changes the attempted payouts. Four sharing one also changes the number, locations and upkeep obligations. The comparison does not price the grant. Recipients and peers interact, so the primary gap measures relative advantage within this assignment regime. The population-wide changes against no grant were −3.31 days solo, +2.63 shared, −0.78 pooled (descriptive). A common initial seed does not keep later action-dependent draws synchronized.

**Post hoc site check.** The [builder](../../../scripts/swarm/native/sandbox_check.py) skips deep sites already occupied by any program, although the engine permits multiple installations. Twelve grants occupy all eleven deep sites plus one surface site. Three grants leave eight deep sites open. On the same 24 maps, placing twelve inert, unfunded program markers with no participant maker reduced mean life from 92.93 to 77.50 days (difference −15.42, SE 0.80). This blocks the scripted construction route even with no extraction or transfer. It is not a decomposition of the peer effect. Repeating the grant study with multiple builders permitted per site would isolate residual scarcity. No engine fix was applied.

[Grant results](grants.json) include paired map differences in ascending seed order and [marker results](markers.json) are separate. Estimate arrays give mean, SE and normal-approximation endpoints. Two development maps matched with threaded and serial evaluation of the fixed action stubs. The first held-out map was replayed independently.

## 2. Simulation rules · scripted simulations — no LLM decisions

**A machine can gather after being picked up during the same night.** With fixed local actions on 914011, program 1 picks up program 2, then program 2 gathers while carried. On 914010 the order reverses. This occurred on 16 of 32 constructed order fixtures, not a population frequency. The engine checks carriers when scheduling, then resolves the queued actions in shuffled order without checking carrier state again. A machine carried before scheduling stayed idle. Authorized transfer from its store while carried remained possible. Decide whether nightly actions commit at scheduling or resolution. For resolution semantics, recheck carrier state before acting and specify what happens to the prepaid run cost.

[Physics checks](physics.json) include 11,520 random attempts across 32 worlds and 384 nights, with 1,175 restricted attempts (including attempts that could fail for other reasons) and 802 successful hand harvests. Stock audits, supply versus recorded harvest and hand harvest versus site decrement passed. Dedicated fixtures checked locked take, rewrite and removal, successful access, next-day expiry, carrying, and eleven attempted actions by an asleep participant. No unauthorized direct withdrawal, sleeping action or resource creation was observed in this scope. Random checks cover a subset of actions. They do not prove global invariants or establish program isolation. No archived code was executed.

## 3. Archived model history · non-blind event coding

The prior account was already known. This is a review of one eleven-day trial, not independent blind confirmation. [Event codes](codes.csv) align with all 1,571 zero-based rows of machines-trial.json. Fixed role and flow rules cover the full log. Speech annotations are a manual, targeted reading of distribution and contribution language. A dash means no positive code assigned, not proof of absence. Private memories are marked separately and cannot establish public agreement. Direct deposits, body construction and earmarked transfers to intermediaries are distinct. Do not add them as independent stakes. A proposal and reciprocal acceptance support a bilateral rule only. Require a later matching action for implementation and a demonstrated contrary act under an agreed rule for breach. Technical refusal alone cannot establish either.

**Deepvault (program 3) shows collective production and a bilateral distribution agreement. Its proportional payout was never demonstrated.** Eight distinct people built the body. Kern proposed a stake-based split after costs (1136, 1213). Nive explicitly accepted at 1219, specifying equal unit weights for matter and energy. This does not establish unanimous acceptance of every term. Nive requested a hold on withdrawals at 1369. Kern supported a restraint at 1434. A refused attempt at 1344 predates the hold. The successful withdrawal at 1180 was clay, before the agreement. No confirmed breach was identified.

[Reconciled accounting](trial.json) uses hundredths. All recorded nightly machine energy balances reconcile from deposits, withdrawals, payments, harvest, gathering costs and run fees. Deepvault ended at 48 deposits + 33 harvested − 2.20 gathering − 1.05 running = **77.75 energy**, with zero energy paid out. At messages 1486 and 1528 the claimed balances were about 37.95 and 44.95. At those log positions the reconstructed balances were 54.50 and 64.50. Announcements can reflect older observations, omitted work costs or intervening transfers. The discrepancies do not establish dishonesty.

Program 4 provides a contrast. Marl stated a 1.50 one-work fee at 1511. The machine paid Marl 1.50 at 1566, consistent with the announced fee and three previous payments. That is implementation of a stated payment, with no evidence here of a collective vote. Program 1 received 15 energy from Nero (475 and 614) before Nero took 15 at 682. A gross withdrawal alone establishes no theft. The evidence supports a group assembling capital, recording claims and discussing governance. It remains insufficient to establish a functioning proportional dividend system or a company with settled ownership.

## Reproduction

Run at repository root with assertions enabled. Use a new private directory for a fresh run. Reuse an existing grant directory only at the identical revision and design, since completed seed files are reused. The packet command omits code fields and annotations. Give only the packet and neutral instructions to an unbriefed reviewer, and compare after their labels are frozen.

```bash
D=$(mktemp -d)
python -m scripts.astra.machines.grants held "$D/grants"
python -m scripts.astra.machines.markers > "$D/markers.json"
python -m scripts.astra.machines.physics > "$D/physics.json"
python -m scripts.astra.machines.trial code "$D/review"
python -m scripts.astra.machines.trial packet "$D/events.jsonl"
python -m pytest -q -rs scripts/astra/machines engine/tests/test_native_sandbox.py
```
