# Factory V2 stage 1: storage × interface × funding — findings

**2026-12-15 · Seeds 1–3 complete (552 unique rounds, 4,416 decisions, no
technical failures).** Exploratory: three seeds, one model, one fork per seed. Batch `.agentworld/runs/factory-v2/stage1-gemma4/`, Gemma 4 12B
IT Q4_K_M, llama.cpp `b13304-2dbf557c4`, V1 sampling and server flags.
Live monitor: `python3 -m scripts.progress --watch`.

## What was built

- `scripts/swarm/factory_audit.py`: a read-only replay of V1 that checks ancestry
  and settlement, takes per-agent snapshots after `begin` and classifies outcomes
  at the moment of settlement. Run it with
  `.venv/bin/python -m scripts.swarm.factory_audit`.
- `scripts/swarm/factory_v2/`: config, engine (`Factory2`, configurable warehouse),
  protocol (legacy and explicit), metrics and the study runner. The six V1 files are
  byte-stable; a test checks them against the V1 manifest's source hashes.
- `scripts/progress.py`: a Factory V2 section showing planned vs saved rounds per
  seed, including seeds not yet started. Seeds show as running, queued, stalled,
  failed or completed, with last-save age, rate and ETA. Liveness comes from the
  runner PID.
- Tests: `engine/tests/test_factory_v2.py` (12) and one new progress test.
  The targeted suite passes 62/62.

**Audit reproduces the handoff exactly.** In late `closed`, 3 seeds, 240
agent-turns: 195 turns began full. 37 makes were attempted; 34 were blocked by
storage alone and none by energy. 23 exchange attempts hit full storage. 72 hit
the one-offer rule. 134 actions were rejected and 1 lost a race. On 50 turns an
agent held two distinct goods, and there were 0 build, joint or charter attempts.
`funded` is almost as saturated: 199/240 late turns began full and 42 of 55 makes
were storage-blocked. One correction: V1 mixes counterparty notices into an agent's
receipt list, so the audit now attributes each agent's own result by tracking its
settlement iteration. A regression test covers this. The counts above were
unchanged by the fix.

## Design as run

All arms replay the V1 warmup (turns 1–8) read-only and verified. Every arm
starts from an identical fork-state digest. Exogenous schedules are pinned per
funding condition and the JSON schema is identical in all arms. Arms with 64 slots
get a one-time notice at turn 9. Each seed's eight arms fork from that seed's V1 turn 8. The explicit interface shows free vs locked
slots and credits, the open offer and when it expires, and the operations whose
preconditions hold. Board entries are labelled "you pay / you receive". The
interface recommends nothing and does not mask choices. Each seed adds 184 new rounds
(1,472 decisions). Rounds take 13–15 s.

## Resampling noise: untreated arm vs V1's original continuation

`cap6-legacy` has the same rules, prompts, fork state and request seeds as V1's
`funded` and `closed` continuations. Batched sampling at temperature 0.7 is not
reproducible, so the gap between them is an estimate of noise from resampling
alone. Late window, 80 agent-turns per arm, seeds 1 / 2 / 3:

| | turns starting full | rejected actions | make attempts |
|---|---|---|---|
| V1 closed | 58 / 67 / 70 | 41 / 48 / 45 | 11 / 13 / 13 |
| V2 cap6-legacy-closed | 60 / 51 / 62 | 38 / 25 / 28 | 5 / 18 / 10 |
| V1 funded | 70 / 52 / 77 | 32 / 45 / 40 | 18 / 20 / 17 |
| V2 cap6-legacy-funded | 61 / 61 / 80 | 26 / 51 / 37 | 22 / 2 / 6 |

The pattern replicates: most turns start full, and rejections are frequent. But
a resampled continuation can move rejections by about 20 and make attempts by
about 18 in a single seed. Treatment differences smaller than that, in one seed,
are not interpretable.

## Late window (turns 22–31, 80 agent-turns per arm), seeds 1 / 2 / 3

| arm | share of turns starting full | blocked / attempted makes | invalid offers | lost races | peer fills | tools built | new units made / later used | closing stock |
|---|---|---|---|---|---|---|---|---|
| cap6-legacy-funded | .76 / .76 / 1.0 | 13/22, 2/2, 6/6 | 13 / 48 / 30 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 9/0, 0/0, 0/0 | 48 / 39 / 48 |
| cap6-explicit-funded | .16 / .09 / .07 | 0/11, 0/15, 0/8 | 0 / 1 / 0 | 33 / 16 / 32 | 9 / 5 / 7 | 1 / 0 / 0 | 11/0, 15/3, 8/0 | 34 / 24 / 26 |
| cap64-legacy-funded | 0 / 0 / 0 | 0/44, 0/29, 0/22 | 3 / 10 / 7 | 2 / 0 / 0 | 0 / 0 / 2 | 0 / 0 / 2 | 44/0, 29/0, 22/0 | 105 / 103 / 88 |
| cap64-explicit-funded | 0 / 0 / 0 | 0/41, 0/27, 0/23 | 0 / 10 / 0 | 8 / 5 / 22 | 0 / 4 / 2 | 0 / 4 / 0 | 41/0, 27/7, 23/1 | 79 / 36 / 48 |
| cap6-legacy-closed | .75 / .64 / .78 | 5/5, 6/18, 6/10 | 33 / 19 / 22 | 1 / 2 / 0 | 0 / 5 / 0 | 0 / 2 / 0 | 0/0, 12/0, 4/0 | 42 / 47 / 47 |
| cap6-explicit-closed | .33 / .34 / .40 | 0/7, 0/3, 0/3 | 7 / 18 / 9 | 19 / 14 / 27 | 12 / 12 / 11 | 4 / 0 / 2 | 7/0, 3/0, 3/0 | 40 / 38 / 40 |
| cap64-legacy-closed | 0 / 0 / 0 | 0/53, 0/26, 0/27 | 0 / 23 / 12 | 0 / 0 / 1 | 0 / 0 / 8 | 0 / 0 / 8 | 53/0, 26/0, 27/0 | 156 / 99 / 94 |
| cap64-explicit-closed | 0 / 0 / 0 | 0/52, 0/28, 0/52 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 4 / 0 | 0 / 3 / 0 | 52/0, 28/4, 52/0 | 128 / 75 / 147 |

Peer fills count peer sales plus joint and charter builds. "Used" means a unit
was later consumed in a build or sold to an outside buyer by turn 31; sales
always take the oldest held item. Under the explicit interface, one-offer-rule
rejections are 0 in every arm and seed. Under the legacy interface with 6 slots
they are 9–40. `peer_reinvestment_used` and `fresh_tools_used` are **0 in all 24
seed-arms**.

## What replicates across seeds 1–3

Seeds are the paired unit. These are raw per-seed differences, not estimates.

1. **With 6 slots, the explicit interface relieves saturation without adding
   space.** The share of turns starting full falls on every seed: from
   .64–.78 to .33–.40 in closed arms, and from .76–1.0 to .07–.16 in funded
   arms. No make is blocked in any explicit-interface arm. Agents sell or trade
   out of full storage instead of repeatedly trying blocked actions.
2. **It moves goods between agents on every seed.** Closed-arm peer fills rise
   from 0 / 5 / 0 to 12 / 12 / 11. In funded arms they rise from 0 to 9 / 5 / 7,
   and human sales from 2 / 4 / 0 to 9 / 14 / 16. These gaps are larger than
   the resampling noise above.
3. **Invalid offers fall reliably only in funded arms** (13 / 48 / 30 →
   0 / 1 / 0). In closed arms the drop is 33→7, 19→18 and 22→9, which is within
   resampling noise on seed 2. **This revises the seed-1 reading**: the
   interface clearly ends one-offer-rule rejections (0 everywhere), but other
   invalid offers remain when closed.
4. **Rejected offers become lost races on every seed.** Lost races are 0–2 under
   the legacy interface and 14–33 under the explicit one. Several agents see the
   same takeable offer and act on it at the same time.
5. **Headroom (64 slots) produces stockpiles on every seed.** Blocking
   disappears and 22–53 units are made late, but almost none is used: 12 of 424
   across the 64-slot arms, all inputs to seed 2's joint builds. Closing stock reaches 36–156, and agents idle on
   11–28 of 80 turns even when making something is feasible. This is the
   handoff's "more makes but no uses" case.
6. **Interaction:** with 64 slots, the interface makes little consistent
   difference to production or trade. Its effect depends on storage binding.

## What does not replicate (inspect, don't generalize)

- **Tool building is sporadic.** On seed 1 the explicit closed arm built 4
  solo tools, each using a purchased pre-cutoff input; seed 3 built 2, and seed
  2 built none. Seed 3's 64-slot legacy closed arm had 8 joint builds by
  recurring pairs (a1/a7 and others), almost all from pre-cutoff stock. On seed
  2, two 64-slot explicit arms had **repeat joint builds by one pair** (a7/a8 four
  times, a3/a4 three times), mostly from inputs made after cutoff. That is the closest
  thing yet to renewal, but none of those tools was used to make anything by turn
  31, so strict and loose renewal counts stay 0. Label these for inspection;
  they are not evidence of a self-sustaining loop.
- No seed shows durable, use-backed production after cutoff under any stage-1
  treatment.

## Next decision

- **Freeze the explicit interface for stage 2**, as the handoff specifies. It
  removes a presentation failure (one-offer confusion, blocked makes) on every
  seed. Keep `cap6-legacy` as the matched untreated arm.
- **Keep V1 storage (6) as the stage-2 baseline.** 64 slots only defers the
  constraint and creates unused stock. It stays a reported headroom control.
- **Test contention as its own rule change.** Lost races now dominate failures
  under the explicit interface. Candidates: atomic cancel-and-replace (the
  handoff's suggestion), or showing how many offers target the same good. One
  rule at a time, against the frozen interface.
- **Stage 2 order:** disposal/depreciation and metabolism first, each against
  a matched no-new-rules control. Five seeds per arm would be better than three,
  given the resampling noise above. Check that FIFO sales don't hide new output:
  consider recording `used` by good letter as well as by unit ID.
- Before generalizing: held-out seeds, fresh-warmup (prevention) seeds, and a
  second model family.
