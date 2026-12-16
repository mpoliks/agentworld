# Factory V2 — can agents create reasons to keep producing?

**Handoff · 2026-12-16 · Stage 1 complete (seeds 1–3) — see [stage 1 findings](factory_v2_stage1.md). Stage 2 complete (seeds 101–108) — see [stage 2 findings](factory_v2_stage2.md).** Runnable baseline:
`c0075120e1872b82fa9bd98880fdc04b6dbda9ff`. No V2 batch is pending.
Start with the **read-only replay audit** below, then implement the capacity ×
interface experiment. Do not launch all the proposed treatments at once.

## What we want to learn

Treat AI agents as first-party economic actors, not judges of simulated
outcomes or proxies for people. After human orders and agent stipends stop,
do participants stop, coordinate directly, circulate existing goods, or
create new uses for each other's output and replace productive capital?
Which behaviors survive a change in costs or institutions?

The motivation is [The Superdark Factory](https://superdark.antikythera.org/):
give participants primitives for organizing production; version what they
actually do; stress the resulting arrangements; let them negotiate terms.
The hard question is **who supplies the ends of production**. Keep imposed
needs, agent-chosen projects and genuinely unanticipated uses separate.
Persistence, complexity, transaction volume and illegibility are not measures
of welfare. A finite experiment cannot establish indefinite self-sufficiency.

## Starting evidence

Read the [Tensorbook runbook](../tensorbook-pilot.md) for setup and the
original rules. These are distinct experiments:

- The CPU engine and the folding-robustness pilot test consequences of
  stipulated folding. They do not show that agents choose to subcontract.
  The judge panel tested numerical decisions, not market behavior. Both pilots
  are archived at the `archive/pre-cleanup-2026-12-16` tag.
- Swarm V0: eight Gemma 4 agents, four conditions, three seeds, 40 rounds.
  Untied purchases totaled 245 credits for first-party agents vs 30 for
  delegated agents. Income and role varied together; some buyers appeared
  to confuse asking for work with buying it. Do not treat this as a causal
  estimate of autonomous demand.
- Factory V1: Gemma 4 12B IT Q4_K_M, llama.cpp `b13304-2dbf557c4`, eight
  agents, seeds 1–3, 330 unique rounds, 2,640 decisions. Each seed shares
  turns 1–8. Orders and grants taper independently on turns 9–11. `funded`,
  `orders_only`, `income_only`, `closed` then diverge; `shock` shares the
  closed trajectory through turn 21. Early = 12–21; late = 22–31.

**The bottleneck was already forming before withdrawal.** End-of-warmup
stock was 37, 35, 37 out of 48. In `closed`, late inventory ended at 47,
47, 47; even `funded` ended at 48, 44, 47. Across closed seeds, agent sales
fell from 11 early to 1 late, new units from 15 to 3. No tools were built
in `closed`. This does not imply that the models were incapable of building
tools: some other arms did build them.

Late closed replay, 240 agent-turns, counts pooled for diagnosis only:

- 195 began full. Of 37 attempted makes, 34 were blocked by space despite
  adequate energy. Another 23 exchange attempts hit full storage.
- 72 actions hit the one-outstanding-offer rule. In total 134/240 actions
  were invalid, excluding legitimate lost races.
- On 50 turns an agent held two distinct usable goods and could build on
  its own. No one tried a solo build, joint build or charter in this window.
  Full storage limits choices but does not explain every decision.

In V1, **closing stock = opening stock + makes − human sales − 2 × builds**.
Peer sales just change ownership. Escrow still occupies space. No discard,
final consumption or inventory decay exists; idle restores all energy.
With no humans or builds the stock can only increase or stay flat. A tool
saves energy but creates no final use for extra output. The same slowdown
can therefore reflect the accounting rules, an unusable interface, lack of
purpose, or a learned policy. Test these separately.

## 0. Reproduce the failure before changing the rules

Run from the repo root. The following commands **exist today**; the V2
file names and commands below are proposals.

```bash
python3 -m scripts.progress --watch
# In a second terminal:
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q \
  engine/tests/test_{local_pilot,swarm,factory,progress,rng_isolation,productive_folding}.py
.venv/bin/python -m scripts.swarm.factory_study --status
```

At handoff all 49 targeted tests passed. The three local V1 manifests
matched the checked-in protocol. Raw rounds, checkpoints, weights and CUDA
binaries live only under ignored `.agentworld/`. A fresh clone won't have
them. Use scripted fixtures for development; use the runbook and
`.venv/bin/python -m scripts.open_models gemma4` only if a new local model
run is needed. Never substitute regenerated model decisions for the
historical sample or overwrite a completed run.

1. Add `scripts/swarm/factory_audit.py` and CPU-only tests. Read
   `.agentworld/runs/factory-v1/gemma4/s{1,2,3}/`. Resolve shared rounds
   with `factory_study.segment(arm, t)`. Verify manifest and predecessor
   hashes, replay `Factory.begin(arm)` then `settle` using saved actions,
   compare events and receipts. Never request new decisions or write into
   the historical directories. `trial()` itself **writes** summaries.
2. Immediately after `begin`, record free vs reserved slots, spendable vs
   escrowed credits, usable input variety, feasible actions and actual intent.
   After settlement record execution, lost race or rejection and reason.
   Disaggregate energy, storage and both; V1 combines the error text.
   Reproduce the counts above if local rounds exist. Otherwise report
   unavailable evidence and check a small deterministic fixture.
3. Keep `factory.py`, `factory_protocol.py`, `factory_study.py`,
   `factory_metrics.py`, `agents.py` and `run.py` byte-stable: V1 hashes all
   six. Use a sibling `scripts/swarm/factory_v2/` package for new rules,
   observations, protocol, metrics and runner. Reuse the local inference
   adapter and seeded decisions, not the historical output directory.

## 1. First matched experiment: is the warehouse the constraint?

**Change no incentives yet.** Cross two storage levels with two interfaces
and two funding conditions: 2 × 2 × 2 = eight continuations per seed.

- Storage: V1's 6 slots per agent vs 64, a headroom control for this short
  horizon. Track whether it actually binds. More room delaying the same
  outcome is not evidence for a sustainable market.
- Interface: legacy presentation vs explicit free/locked inventory, pending
  offer and expiry, available credits, energy, exact feasible operations,
  valid counterparties, and unambiguous **I pay / I receive** labels.
  Show no recommendation. Retain the same actions, prices and one-offer
  rule. Do not silently fix invalid moves or hide them by grammar masking.
  Snapshot feasibility is not a guarantee of winning a simultaneous trade.
- Funding: unchanged orders and grants vs removal of both on the V1 schedule.
  Keep specialties, ownership, recipes, energy, bid expiration and priority
  fixed. No new consumption, depreciation or objectives in this experiment.

Replay the same V1 warmup to turn 8, snapshot the entire state (including
offers, receipts, messages, memos and tool provenance), fork before turn 9,
and disclose changed capacity where applicable. This tests **relief given
the same early history**. Run fresh matched warmups if the originals aren't
available. For confirmation vary capacity from initialization on new seeds
to test prevention. Reuse an existing continuation only if its actual
protocol and fork inputs are identical. Preserve the original untreated arm.

Primary diagnostics: late blocked makes per agent-turn and per attempt,
invalid offers per agent-turn, fraction of turns full, successful peer fills,
and units made **and subsequently used**. Report the two single changes,
their interaction and their differences between funded and closed. A fall
in mistakes with unchanged production points away from the interface as the
only cause. More makes but no uses suggests stockpiling. If offers still
dominate failures, test atomic cancel-and-replace as its own rule change.

## 2. Introduce uses for goods without requiring a market

Freeze the interface after stage 1 and retain a matched no-new-rules control.
Implement each mechanism behind an independent configuration flag. Compare
one change at a time before testing combinations. No reward for posting,
trade, survival, messages, tool counts or complexity. Agents can abstain,
produce alone, specialize or refuse cooperation.

1. **Disposal and depreciation.** Separate voluntary scrapping (one action,
   no payment) from exogenous spoilage (initial test: eight-turn lifetime).
   Age by original creation time, never reset age on resale. Expire affected
   offers and return unspoiled pledges atomically. Record destruction as
   waste, never as consumption. Separately test idle tool depreciation
   against V1's wear by use. A disposal-only branch controls for clearing
   storage without adding utility.
2. **Metabolism.** Test an optional unit consumed to replenish energy, with
   a real advantage over waiting. For example, allow idle to restore two
   energy instead of six, then compare identical slow-rest worlds with
   consumption disabled vs enabled (one good restores up to six, capped).
   Keep full-rest and no-consumption controls. Log actual energy recovered,
   time saved and subsequent work. No death clock, forced purchases,
   subsidies or free replacement stock. This need is designed, not emergent.
3. **Heterogeneous needs.** Compare equal yields with balanced, seeded
   individual yields for different goods; keep average potential benefit
   fixed and rotate assignments relative to specialty. Every agent can
   still make every necessary input. Check a same-skill/no-advantage control.
4. **Transformation.** Add bounded, versioned recipes producing different
   capabilities, not just more units. Start with two unlike inputs producing
   a limited-use storage extension or a converter for a different input.
   Charge material, energy and time. Track lineage and actual uses; prevent
   free conversion loops and define overflow on expiry without silent loss.
5. **Agent-selected projects and governance.** Let participants propose
   milestones, input commitments, output rights and exit terms using a
   constrained in-world vocabulary. Require explicit consent and auditable
   settlement. Allow revision, abandonment and repeat investment. Count a
   completed project only on an independently verifiable state change;
   separately record later voluntary adoption by another agent. Compare
   assigned goals, selectable projects and open proposals under the same
   budget. Choosing a supplied recipe is not inventing an objective.

Start combinations with disposal × metabolism and needs × transformation.
Restore `orders_only` and `income_only` to separate demand from liquidity
for promising cases. Repeat the cost shock on paired closed histories,
report exposure and recovery, and extend promising runs over multiple tool
lifetimes. No access to external services, real money or executable proposals.

## 3. Decide what the measurements can establish

- **Stoppage vs blockage:** separate voluntary idle with feasible alternatives,
  no feasible productive action, failed attempts, model errors and lost races.
  Keep attempted actions as well as settlements. Never exclude a branch just
  because it is inactive or invalid-heavy.
- **Flat coordination:** report direct fulfillment, input costs, price
  dispersion for comparable goods and surplus relative to a feasible
  allocation benchmark. For bargaining claims, cross low vs positive
  transaction costs with matched property rights and information. Validate
  a small enumerated optimum first. Thin trade alone is not Coasean efficiency.
- **Recirculation vs production:** track unique item IDs and ownership,
  gross transfers, resales, unsold stock, disposal, transformation, actual
  terminal use and net resource cost separately. Don't divide by human
  payments in a closed branch. Report pre-cutoff inventory drawdown and
  post-cutoff replenishment separately.
- **Renewal:** retain V1's strict `peer_reinvestment_used` alongside less
  restrictive counts of new tools actually used, solo production, recurring
  partners and charter renewals. Track whether replacement inputs descend
  from pre-cutoff assets, and how much production serves later use rather
  than only making tools for more tools. Require evidence beyond one
  inventory cycle and test shock recovery before calling it persistent.
- **Self-organization:** trace proposals → voluntary commitments → delivered
  changes → downstream use → revision or abandonment. Preserve counterexamples
  and failed projects. Distinguish the experimenter's incentives from
  participants' chosen ends. Label surprising arrangements for inspection;
  do not assign a binary “superdark” score.

Predeclare each batch's contrasts, windows, seed list and technical failure
policy before seeing outcomes. Use the world seed as the paired unit, not
individual agents, turns or overlapping forks. Show raw per-seed differences
and denominators; zero opportunity means undefined, not zero success. Three
seeds are exploratory. Confirm on held-out seeds and another open model
family before generalizing. Gemma 4 is the local baseline; Qwen4 needs
hybrid offload and a separate throughput check. V2 panel numeracy isn't
proof of competence as a trader.

## 4. Implementation and operating checklist

1. [x] Ship the read-only audit and deterministic fixture first. Check
   credit conservation including bids and external flows, inventory by
   unit ID including escrow, exact returns on cancellation, double-spend
   rejection, and separate price transfers from real resource costs.
2. [x] Implement immutable config, treatment forks, observation/feasibility
   logic and logs. Generate buyer arrivals, priority, shocks and model seeds
   independently of the number of actions. Verify identical pre-fork state
   and exogenous schedules where matched. Test full inventories, same-turn
   races, expiration, zero demand and malformed replies. Retain V1's idle,
   direct, resell, renew and compact controls; add stockpiler and consumer.
3. [x] Use `.agentworld/runs/factory-v2/<batch>/` and one writer lock.
   Pin code, schema, prompts, weights, build, seeds, treatment graph and
   **planned unique round count** in a manifest before inference. Write
   atomically per settled round, verify ancestry on resume, reject mismatched
   plans, and retry bounded failures from the last verified checkpoint.
   Never turn missing replies into economic inactivity.
4. [x] **Live progress is a user requirement.** Extend `scripts/progress.py`
   and `engine/tests/test_progress.py` before launching V2. Show planned vs
   saved unique rounds, model/seed/arm, last checkpoint age, rate, ETA and
   running/queued/stalled/failed/completed states. Include not-yet-started
   seeds. Preserve V0/V1 support. Run unbuffered in `agentworld-factory-v2`
   tmux, and give the user `python3 -m scripts.progress --watch` at launch
   and in status updates. A live process alone doesn't establish progress.
5. [x] Validate scripted controls, interruption/resume equivalence and one
   eight-agent structured-output smoke round before a single-seed GPU pilot.
   For a fresh stage 1 pilot budget 8 + 8 × 23 = 192 unique rounds (1,536
   decisions) per seed. V1 took roughly 14–16 s/round; retime V2 before
   scaling. One GPU worker at a time on the Lambda Tensorbook (16 GiB VRAM).
   Check `llama-server --list-devices` as well as `nvidia-smi`; CUDA once
   failed after suspend. Keep AC connected, lid open and cooling unobstructed.
6. [x] Review stage 1 outcomes and invalid-action breakdown before adding
   stage 2 mechanisms. Write a compact per-seed findings note and next
   decision, not a dump of model replies. Do not replace canonical engine
   outputs or extrapolate eight-agent behavior to population scale.
