# Factory V2 stage 1: storage × interface × funding — findings so far

**2026-12-15 · Seed 1 complete; seeds 2–3 running.** Exploratory (one seed is
not evidence). Batch `.agentworld/runs/factory-v2/stage1-gemma4/`, Gemma 4 12B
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

All eight arms replay V1 seed 1, turns 1–8, read-only and verified. Every arm
starts from an identical fork-state digest. Exogenous schedules are pinned per
funding condition and the JSON schema is identical in all arms. Arms with 64 slots
get a one-time notice at turn 9. The explicit interface shows free vs locked
slots and credits, the open offer and when it expires, and the operations whose
preconditions hold. Board entries are labelled "you pay / you receive". The
interface recommends nothing and does not mask choices. There are 184 new rounds
(1,472 decisions) and no technical failures. Rounds take 13–15 s.
`cap6-legacy` is the untreated control. In late `closed` it matches V1's seed 1:
60 vs 58 agent-turns began full, and 38 vs 41 actions were rejected.

## Seed 1, late window (turns 22–31, 80 agent-turns per arm)

| arm | full | makes (blocked) | invalid offers | lost races | peer fills | tools | units made | closing stock |
|---|---|---|---|---|---|---|---|---|
| cap6-legacy-funded | 0.76 | 22 (13) | 13 | 0 | 0 | 0 | 9 | 48 |
| cap6-explicit-funded | 0.16 | 11 (0) | 0 | 33 | 9 | 1 | 11 | 34 |
| cap64-legacy-funded | 0 | 44 (0) | 3 | 2 | 0 | 0 | 44 | 105 |
| cap64-explicit-funded | 0 | 41 (0) | 0 | 8 | 0 | 0 | 41 | 79 |
| cap6-legacy-closed | 0.75 | 5 (5) | 33 | 1 | 0 | 0 | 0 | 42 |
| cap6-explicit-closed | 0.33 | 7 (0) | 7 | 19 | 12 | 4 | 7 | 40 |
| cap64-legacy-closed | 0 | 53 (0) | 0 | 0 | 0 | 0 | 53 | 156 |
| cap64-explicit-closed | 0 | 52 (0) | 0 | 0 | 0 | 0 | 52 | 128 |

Peer fills count peer sales plus joint and charter builds. "Units made then used"
means later consumed in a build or sold to an outside buyer by turn 31. It is
**0 in every arm**: sold items are always the oldest held, so recent output
never leaves storage within the horizon.

## Reading (seed 1 only)

1. **Headroom removes blocking but produces stockpiling, not a market.** With
   64 slots, blocked makes and invalid offers fall to about 0, and late production
   rises to 41–53 units. There are no peer fills and no tools, and no new unit is
   used. About a third of turns are idle even though making something is feasible.
   Closing stock reaches 79–156. This is the handoff's "more makes but no uses"
   case.
2. **The explicit interface changes behaviour at the V1 capacity.** In
   `cap6-closed`, late invalid offers fall from 33 to 7 and one-offer rejections
   from 23 to 0. The share of turns starting full falls from 0.75 to 0.33, and
   peer fills rise from 0 to 12. The first closed-arm tools appear: 4 solo builds,
   each consuming an input bought from a peer, and 6 tooled units. The funded arm
   moves the same way: 0→9 peer fills, 2→9 human sales and 13→0 invalid offers.
   Because those mistakes fell while trade and building rose, the interface
   (legibility) is a real cause, not only storage.
3. **But mistakes become races.** Explicit arms show 19–33 lost races late,
   against 0–1 under the legacy interface. Several agents see the same takeable
   offer and all go for it. The one-offer rule stops being the binding friction
   and contention becomes it. This is not yet a reason to change the rules; check
   it on seeds 2–3 first.
4. **Interaction:** the interface mainly matters when storage binds. With 64
   slots, legacy and explicit arms look alike: pure production, no trade. Funding
   mostly shifts levels: human sales exist only in funded arms.
5. **No renewal.** `peer_reinvestment_used` = 0 and `fresh_tools_used` = 0
   everywhere. The tools built in the closed arms used pre-cutoff inputs.

## Next decision (after seeds 2–3)

- If (2) and (3) replicate, freeze the explicit interface for stage 2, as the
  handoff specifies. Treat contention as a separate rule test: atomic
  cancel-and-replace, or an indication of how many others can take the same
  offer. Don't fold it into the interface.
- The 64-slot result says headroom alone creates stockpiles. Stage 2's
  disposal/depreciation and metabolism arms are the natural next test, each
  against a matched no-new-rules control, one mechanism at a time.
- Before generalizing: held-out seeds, fresh-warmup (prevention) seeds, and a
  second model family.
