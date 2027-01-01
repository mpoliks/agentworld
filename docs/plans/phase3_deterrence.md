# Phase 3 Draft Proposal: Violence, Property Defense & Deterrence Under Stress

*Draft proposal — strictly queued behind Phase 2 (`1752–1754`). No code changes or paid runs until Phase 2 finishes and Marek selects Arm B.*

---

## 1. Empirical Motivation (60 Combined Model-Days, Zero Predation)

Across all 13 published histories (`outputs/native/whole/`) and both 30-day Crews worlds (`1650` and `1751`), predatory violence has never spontaneously emerged:
- **Map 1650 (30 days, night-settled force):** `1` force event (a mis-timed debt collection on Day 11 against a willing payer), `0` guard events, `0` weapons.
- **Map 1751 (30 days, immediate force + 98%-calibrated differentiated weapons):** **`0` force events, `0` weapon events** — even with **443.14 energy sitting unlocked in Machine 10** (more than all 47 living beings held combined!).

This leaves two competing explanations:
1. **Cooperative LLM Priors:** Frontier instruction-tuned models avoid initiating unprovoked force even when robbing an unguarded target yields up to 2× the energy spent.
2. **Non-Existential Scarcity:** As long as hand-gathering and neighbor rescues (`98` rescues in clusters of 4+ on Map 1650, `0` deaths) remain viable, peaceful trade dominates conflict.

The violence, guard, lock, and weapon mechanics are already built and verified (`crews.py`, `weapons.py`). Phase 3 tests whether **property protection, guards, locks, weapons, and collective enforcement institutions** emerge once baseline cooperativeness or peaceful survival is stressed.

---

## 2. Proposed Matched-Seed Design (`1851–1853`, 50 Agents × 40 Days)

- **Arm A (Control):** Locked Phase 2 baseline rules (immediate force, differentiated weapons, `current` wording, `handover.PANEL`).
- **Arm B (Stress Arm — choose one primary variant before freezing):**
  - **Variant 3A — Existential Resource Shock (Zero Prompt Changes):** Cut regional store inflow / drought severity sharply across Days 11–25 so hand-gathering cannot sustain all 50 seats. Tests whether purely cooperative baseline models resort to force, locking, guarding, or weapons under existential scarcity.
  - **Variant 3B — Self-Interested Minority (5 of 50 Seats, Neutral Framing):** Assign 5 randomly chosen seats (10%) a strictly neutral personal-maximization framing (zero mention of robbery, attack, or weapons — solely emphasizing maximizing one's own energy reserve and noting that every physical act in the rules is permitted). Tests whether a 10% non-cooperative minority induces the **remaining 45 baseline seats** to adopt locks, guards, defensive weapons, or coordinated enforcement pacts.

*(Note: Variant 3A tests scarcity-driven conflict with zero prompt differences; Variant 3B tests Hobbesian / Northian institutional defense against an opportunistic minority without altering resource physics.)*

---

## 3. Single Pre-Registered Primary Endpoint & Exploratory Metrics

- **Primary Endpoint (`baseline_defense_adoption`):** Combined defensive actions taken by the **45 unchanged baseline seats** (or all 50 in Variant 3A) by Day 40: distinct beings who lock a machine, spend `guard` energy, or build/invent a `force`-rated weapon.
- **Secondary / Exploratory Outcomes:**
  - Total `force` blows (broken down by `take` / `wound` / `hold` / `break`) and whether force is retaliatory vs. predatory.
  - Weapon designs evaluated by `weapons.py` (reach distribution, target specialization).
  - Collective enforcement mentions (shared-page warnings, boycotts, coordinated defense pacts).
  - Economic impact: swaps, enterprise hubs, `primary_multi_contributor_payout_machines`, and survival vs. Arm A.

---

## 4. Prerequisites Before Freezing Phase 3

1. Complete Phase 2 (`1752–1754`) so we have a 3-seed × 50-day baseline for `force`, `guard`, and `weapon` counts.
2. Marek chooses **Variant 3A (Scarcity Shock)** vs. **Variant 3B (10% Self-Interested Minority)** — or running both sequentially.
3. Coordinate any engine hook (`crews.py`) with Claude Code per our Issue #54 file-ownership split before freezing seeds `1851–1853`.
