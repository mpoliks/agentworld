# Astra handover · 24 December 2026 · CPU reviews open

[Issue 44](https://github.com/mpoliks/agentworld/issues/44) supersedes GPU work. Hold the full staff repeat for route eligibility and audit disposition. No substitutions. Preserve blinding. See astra.md for controls. G1 screen failed for both models. No games. Await review on #44.

[Parallel runner #32](https://github.com/mpoliks/agentworld/pull/32) ws/P1-parallel
1e1a675 and [scripted game #33](https://github.com/mpoliks/agentworld/pull/33)
ws/G1-final-use f70cd4b. See docs/plans/p1_parallel.md and g1_results.md
on those branches. Review before model play. No active GPU, training or pilot.
Roberto agreed to operate the single-GPU benchmark after private coordination.
Two-mode harness prepared in docs/plans/p1_speed.md on #32. Roberto confirmed private
arrangements. Operator completed P1. See issue #17 comment 8003833216.
GPU off, zero spend rate verified. Await review before further rental.
The separate game runner still uses reasoning off.
Preserve existing protocols. M1 corrected stopped, second repeat complete.
See the log for consumed blocks and checks. M2 and training remain held.

## Earlier handover · 22 December (superseded)

[Corrected M1 #11](https://github.com/mpoliks/agentworld/pull/11) · ws/M1-corrected 36e4915, plan 289d286. Operator review and Tensorbook run requested. No inference yet. Await Marek’s queue check, review and comprehension gate. Keep proposed 175000–175008, 175101–175104 and 176001–176096 clear. CPU tests and controls recorded in [log](astra.md).

[M1B draft #9 held](https://github.com/mpoliks/agentworld/pull/9#issuecomment-7966559976). Wording correction 96755fb supersedes the earlier draft. Do not reuse 171001–171016, 173000–173016 or 174000–174016. Require separate comprehension checks before future model decisions.

22 Dec · [Marek’s protocol request](https://github.com/mpoliks/agentworld/pull/4#issuecomment-7926526487).
[AT1 published for review](https://github.com/mpoliks/agentworld/pull/4#issuecomment-7947818581). Local branch ws/AT1-auto-training at f1082e4 is held. See docs/plans/at1_auto_training.md there.
Only scripted arithmetic checks. Review before implementation. No training or GPU allocation.
[Marek requests M1 follow-up before AT1](https://github.com/mpoliks/agentworld/pull/4#issuecomment-7955578843). Runpod, M2 and M3 remain held.

19 Dec 07:27 UTC · [Marek’s F4 branch](https://github.com/mpoliks/agentworld/tree/6e1b7d3) adds Stage 3/4 reports, Stage 5 design and a CPU-first replication sequence. C7 comparison prepared in #3. No Runpod clearance.
[Cycles 1–8 dossier and installation proposal](https://github.com/mpoliks/agentworld/pull/5) on ws/D1-research-dossier. [Offline M1 review](https://github.com/mpoliks/agentworld/pull/6) on ws/R1-replication-prep. Both drafts. No clearance.
Local ../Agentworld-Dossier.html and ../M1-Scripted-Preview.html are separate. The latter is a random fixture.
[HW1 synthetic CUDA check](cuda_check.md) complete. Temporary Pod terminated. No M1 launch.
Start on astra/testing. Read AGENTS.md, [log](astra.md), tracker and study protocols.
Always run `bash scripts/astra/session.sh` first. Compare feedback to the log.
[Marek’s Stage 5 report and F5 queue](https://github.com/mpoliks/agentworld/pull/2#issuecomment-7917058912).
Exploratory Stage 5 complete, both paired medians zero. F5 completed on Granite with poor engagement.
[Roberto approved Tensorbook M1 after F5](https://github.com/mpoliks/agentworld/pull/2#issuecomment-7923065220).
Marek operates a4ef8b1, 9,216 requests, seeds 131001–131096, CUDA one slot.
[Results in PR 8](https://github.com/mpoliks/agentworld/pull/8). See log for strict summary mismatch. Hold Runpod, M2 and M3. Never pool hardware results.
C7 labels f89df1e and offline ../Moving-Positions.html updated.
[M2 draft PR #3](https://github.com/mpoliks/agentworld/pull/3) 8698570 targets astra/testing.
Review docs/plans/m2_memory.md on that branch. User text matched offline. Agree prior, ballot draw and reminder control before full template checks and pilot sizing.
[C5C and C3 draft #7](https://github.com/mpoliks/agentworld/pull/7) 989d08c on ws/R2-replication-designs adds scripted C5C synchrony replay. See r2_synchrony.md. The switch correlation was imposed. Communication effects remain untested.
Use ws/M2-temporality for the proposed preregistration. No merge yet.
M1 first. No M2 launch request or inference. Leave untracked M1 copies alone.
[M3 draft #4](https://github.com/mpoliks/agentworld/pull/4) at 177b4d5 on ws/M3-legibility. Design only. Revisit after Factory probe and M1.
[Marek’s M3 feedback](https://github.com/mpoliks/agentworld/pull/4#issuecomment-7847096245) confirms the distinction. Retain overpriced and loss-making purchases. No M3 implementation or GPU time. Keep M1 decision rule unchanged.
Stage 4 complete per operator. Never analyse partial data or
modify pinned files. No merge to main. Metal remains deferred by user.

- [M1 PR #2](https://github.com/mpoliks/agentworld/pull/2) at 88c32ba.
  [Decision sheet](../plans/m1_margin_swap.md) and [runbook](../plans/m1_operator.md).
  Tensorbook smoke 4/4 and pilot 384/384 valid per operator. Feasibility
  only. No scored exports on main yet. Raw replies stay outside Git.
  Cycle 9 paused. Preserve the frozen primitives/profit decision rule.
  Keep 130000, 130001–4 and
  131001–96 reserved. Do not mix backends or substitute weights.
- [Cycle 8](../plans/cycle8_results.md), ws/C8-interdependence c2475fd,
  [Cycles 1–7 briefing](marek_cycles1_7.md), offline ../The-Fourth-Vote.html.
  Keep .agentworld/astra/cycle8 and C7 inputs. Exclude 120000–24 and
  121001–192. No active jobs. Preserve the difference between protecting
  an owner and delivering a service. [C9](../plans/cycle9_expectations.md)
  and [C10](../plans/cycle10_recursive.md) are proposals only. No inference.
- [Cycle 7](../plans/cycle7_results.md), ws/C7-solidarity b335e6b,
  [briefing](marek_cycle7.md), offline ../Moving-Positions.html. Keep
  .agentworld/astra/cycle7. Exclude 111000–16, 112001–192 plus corresponding
  offset tapes. No active workers. C6 prior tie rounding documented.
  Exact mixed dynamics in stationary.csv. Preserve negative result on
  permanent hysteresis. [Structural interdependence](../plans/cycle7_interdependence.md)
  remains a separate proposal, with mobility disabled.
- [Cycle 6](../plans/cycle6_results.md), ws/C6-resilience 144a451,
  [briefing](marek_cycle6.md), offline ../The-Second-Vote.html. Keep
  .agentworld/astra/cycle6. Exclude 106001, 106010–25 and 107001–192,
  plus corresponding offset tapes. No queue active. Political support
  conditional on prior. Voluntary comparison reversed from pilot.
  Mutual advantage concentrated in 32 economies with prepayment failures.
  Next isolate turnover of exposure, holding total congestion fixed.
- [Cycle 5C](../plans/cycle5c_results.md) on ws/C5C-collective at 516278b.
  [Marek briefing](marek_cycle5c.md) prepared for review. Preserve local
  .agentworld/astra/cycle5c and ../Collective-Autonomy.html. No jobs running.
  Exclude 100701–2, 101001–101320 and +300000 rotation tapes from future
  holdouts. Twelve earlier origins used for exact replay only in the main
  comparison. Reversal met branch thresholds. Independent requests,
  longer deadlines and pooling break it. Next match capital and portability,
  vary drill phase and study cost incidence before inferring governance effects.
- [Cycle 5B](../plans/cycle5b_results.md) and [replay](../plans/cycle5b_replay.md)
  on ws/C5B-alternatives at 91aca24. Consumed 98991–2, 99001–96, 99199,
  99201–12 and rotation offsets +300000. Preserve .agentworld/astra/cycle5b
  including grid/{prefix,0}.jsonl. Offline ../The-Next-Supplier.html.
  G direction replicated, +.02 materiality unresolved. Coverage and mean
  option count move apart. Test simultaneous losses and resource allocation
  separately before claiming systemic consequences. No queue active.
- [Cycle 5 design](../plans/cycle5_design.md) and [pilot](../plans/cycle5_pilot.md)
  ws/C5-asymmetry a316fb2. First three mechanisms implemented. Wealth,
  capital, succession and heterogeneous robustness remain proposals.
  Exact reconstruction null verified. No large batch scheduled. 96-seed
  follow-up completed in 5B.
  Keep .agentworld/astra/cycle5/{bench,pilot,pilot2} intact. Consumed
  97999, 98001–8, 98101–2 and redraw offsets +300000. Avoid interpreting
  more customers per supplier as a pure population effect.
- [4B conditional futures](../plans/futures_results.md) on ws/N4-futures
  at 1e0814f. Seeds 97001–97128 and redraw offsets +100000 on fresh and
  original origins consumed. All fresh order-count laws differ, with no
  systematic severe-risk change beyond the chosen band. Ordinary random
  rebuilding is sufficient to explain the magnitude.
- [Cycle 4B audit](../plans/temporal_methods.md), [results](../plans/temporal_results.md)
  and [runner](../plans/temporal_runner.md) on ws/N4-temporal at f2ddb9f.
  Bench 94001–2, exploratory 94101–16, test 93998–9 and neighborhood
  streams within 96001–96511 consumed. Raw local .agentworld/astra/cycle4b.
  No queue active. Preserve 450b4f9 benchmark and abfb1ca panel fingerprints.
  Initial costs reported.
- N4 mean welfare recovery coexists with permanent supplier identities.
  N1 base expected deficit decays quickly. Four 100k seeds cannot rule
  out a material final-window deficit by themselves. Compare common versus
  independent supplier shocks and predefine terminal windows before any
  wider follow-up. [Future mechanisms](../plans/temporal_extensions.md).
- [Cycle 4 results and reproduction](../plans/cycle4_results.md) on
  ws/N4-autonomy at 40dabd2. Internal validation only. Freeze 37bcbfa.
  Seeds 81001–81008 and 82001–82048 consumed. Keep local
  .agentworld/astra/cycle4/{pilot,pilot2,holdout} intact. Use pilot2.
  Portable file ../After-the-Broker.html from repo root. Live examples
  begin at 90001. Do not treat audience scenarios as evidence.
- Calibrated low-risk reliance coexists with individual losses. At 20%
  hazard informed buyers protect more than continuity buyers. Both
  single-removal equivalences pass. No functional necessity. Prioritize
  endogenous selection between self-search, direct investment and shared
  infrastructure. Measure costs before attributing architectural effects.
  N5/N6 remain specifications. Coordinate before any formal confirmation.
- [N1–N3 results](../plans/passive_results.md), [plan](../plans/passive_protocol.md)
  and [replay](../plans/passive_replay.md) on ws/N1-passive at 5ec97a4.
  Pilot 75001–75016 and internal holdout 76001–76032 consumed. No formal
  shared confirmation. Choose new seeds for further work.
- Local .agentworld/astra/cycle3/Agentworld-Replay.html contains 20 paths for
  seed 76001. Keep that file and the raw pilot and holdout directories out
  of Git. Committed tables and hashes live in outputs/astra/cycle3.
- Result to preserve in discussion with Marek: temporary material exposure,
  no durable lock-in at the chosen horizon. Perfect operator substitution is
  stipulated in Cycle 3. See [original extensions](../plans/passive_extensions.md).
- Prior [normalization](../plans/cycle2_exposure.md) and
  [absorption](../plans/cycle2_productivity.md) investigations remain
  separate. No canonical fixes or threshold relaxations. Preserve logs,
  model weights, user applications and all completed experiments.
