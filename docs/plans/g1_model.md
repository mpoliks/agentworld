# G1 · Model coordination pilot proposal

Draft before any hosted play. The original scripted controls and their outcomes
stand unchanged. This proposal addresses the [review](https://github.com/mpoliks/agentworld/pull/33#pullrequestreview-6483457963).
The game has fixed partners, imposed complementarity and automatic exchange.
It measures coordination with a safe outside option. It cannot identify demand
creation, bargaining, supplier choice or the evolution of firms.

## Screen

Use the same model for all eight seats. Screen Qwen4 35B and Inkling 2 Mini
separately before games, with the same rules as play. Each request starts
fresh. No feedback or retained screen context. Ten deterministic items each
on calendar life, unmatched offers and the best four-turn plan given a fixed
partner policy. Require 9/10 within each family, a stricter choice than 90%
pooled. Count invalid or truncated answers as wrong. Stop on provider failure.
No resampling failures or switching providers. Items are related variants,
not 30 independent observations. Unmatched offers always yield zero, so a
constant answer can pass that family. The screen detects some misunderstandings,
not strategic competence.

## Decisions and outcomes

Use game.py settlement and pair-indexed orders. Seat indices are local to
each pair. Each agent maximizes its own bundles. It sees both equipment
lives, both players’ preceding moves and the current order recipient.
No messages, future draws or partner moves from the current turn. At turn 9
both arms explicitly rule out future orders. Wording identifies departure
versus absence. Retain all turns, orders, decisions, state and use privately.
A malformed move halts the history without substituting a default action.

Proposed pilot compares leave minus never, paired by history within model.
Report completed pairs, missingness, individual use, exports on turns 1–8,
equipment at entry and raw use U on turns 9–51. Primary coordination score
is (U − 344) / 168. Eight people × 43 turns at Home give 344. Four initially
unequipped pairs can reach 512 by repeating Build and three mutual Offers
and optimizing the last three turns. Starting equipped can reach 528.
Do not clip. Earlier investment is excluded from U, so report whole-game
use too. This contrast includes equipment, information and history effects.
It does not isolate memory. Never has no order randomness. Repetition there
samples stochastic model replies, not distinct market shocks.

## Execution boundary

Offline only. Run python -m pytest -q scripts/astra/final_use. No paid entry
point. Before a pilot, freeze fresh history IDs, routing, request limits,
cost ledger, stopping and missingness rules in a separate launch plan.
Target ten paired histories per eligible model subject to a shared USD 10
ceiling including screening. Two models would need up to 16,320 game calls
plus 60 checks. Verify affordability before committing. No confirmatory
claim or change to the staff protocol.

## Exploratory preflight only · 24 December

This addendum opens the comprehension screen only. No paid game, pilot
or confirmation. Keep the existing bank and answers from f06cc2d.
Roberto owns g1-screen-v1. IDs are model name plus item index 0–29
in that namespace. They separate cache keys, not provider sampling seeds.
Two independent streams, one sequential pass per model. Use hosted.Asker
and CHEAP at 2127817, PrimeIntellect only, Qwen4 35B FP8 and Inkling 2
Mini FP4, low effort, 2048 completion tokens including reasoning, no fallback.
Use the hosted retry policy for transport faults only. No repeat of incorrect
or truncated responses. Preserve raw evidence privately. Reserve at most USD 1
of the shared USD 10 for this screen. Carry the ledger forward. Expect minutes.
Stop at the report regardless of passes. Require a merged pilot plan before games.

From the clean 2127817 checkout with the G1 tree on PYTHONPATH run
`python -m scripts.astra.final_use.screen_run --screen-only --out "$PRIVATE_G1"`.
Use a fresh private directory outside Git and reuse only for interruption.
