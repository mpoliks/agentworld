# Phase 2 Protocol (v2): Total Effect of Cheaper Thinking (`1752–1754`)

*Amended pre-registration before any Phase 2 model play begins (incorporating Gate 0 results from `1751` + 96-case comprehension and independent reviews by Claude Code and Roberto Alonso Trillo on [Issue #54](https://github.com/mpoliks/agentworld/issues/54)). Builds on [crews.md](crews.md) and [crews_1751_review.md](crews_1751_review.md).*

---

## 1. Gate 0 Results (Completed 1 Jan 2027)

1. **Exploratory `1751` reached Morning 31 (`d993fff`, 5,232/5,232 readable looks, 0 lost):**
   - Replicated Map 1650's macro pattern: `34/47` living awake, construction fell `386.92 → 121.12 → 30.84` across 10-day windows, Machine 10 held `443.14E` vs. `335.27E` held by all living participants, `101` swaps, `20` recurring pairs, `8` hubs, `0` force/weapon events, and `0` eligible 10-day continuity windows at 30 days.
   - Format refusals per 100 looks **fell** (`7.28 → 5.99 → 3.93`), while state refusals **rose** (`6.68 → 10.75 → 16.10`, dominated by energy exhaustion).
2. **Six-Model Comprehension Benchmark (`crews_comprehension.py`, 96/96 complete):**
   - `current` vs. `legend`: `45/48` readable each, `4` vs. `3` format refusals, `16/18` vs. `15/18` transfer passes (all 6 unreadables and all 7 format refusals came from `gemma4`).
   - `inkling2mini` passed explicit `orders` in both arms and chose delegation in neither.
   - **Locked Gate 0 Decision:** Retain unmodified **`current` wording** for Phase 2 (do **not** pass `--legend`). Hold `handover.PANEL` constant.

---

## 2. Research Question & Honest Identification

Map 1650's machine-by-machine audit (`2d9540b`) showed that 16 of 19 energy machines failed operationally (6 deep pumps on unreachable stores, 2 waiting on `"wait until given 5 energy"`, 2 word-renames, etc.) — so the Day 11–30 construction slowdown cannot be attributed purely to thinking fees. Meanwhile, lowering thinking fees (`think_scale: 1.0 → 0.25`) both lowers the marginal price of every decision (solo digging, machine operation, and bilateral contracting) *and* releases energy across the economy.

Accordingly, Phase 2 estimates the **total effect of cheaper thinking** (`think_scale 0.25` vs. `1.0`) across 50 days — not a pure Coasean substitution effect in isolation. A fixed daily waking-cost surcharge is **not** bundled into Arm B (as it would redistribute energy from quiet to frequent thinkers and could alter survival); wealth-compensated thinking remains a separate future intervention. To decompose mechanisms descriptively, `coase_compare.py` records exact thinking energy spent, awake consumption, machine stocks, and **social/dealing turns vs. solo foraging turns** in both arms.

---

## 3. Pre-`1752` Engine Prerequisite (Completed on `main` at `04aa306`)

Completed before launching `1752` (see [relays.md](relays.md) and [relays-check.md](../findings/relays-check.md)):
1. Built `scripts/swarm/native/relays.py` (`--relays` on top of `--crews`): `3%` nightly energy leak above `10.00E` (beings) / `5.00E` per `24.00` matter (machines) / `0.00E` (ground), `4` multi-region demand relays (`1 mix/day`, `10`-day rotation, `16 / 24 / 48E`, P3-Direct settlement), springs unchanged at depth `8`, plus the purely factual idle-machine notice (`after 8 hours`).
2. Passed all six pre-registered zero-cost calibration rules on 16 unseen maps (`5301–5316`, 50 days) using the realistic Map-1650-calibrated `relays_check.py`.

---

## 4. Experimental Design (Matched-Seed A/B × 50 Days)

- **Population:** 50 founders per world (`handover.PANEL`, identical seat-to-model assignment per seed).
- **Seeds:** `1752`, `1753`, `1754` (3 fresh matched pairs = 6 worlds).
- **Horizon:** **50 days** provisionally (5 equal 10-day windows, giving slow-payback assets time to compound and producing builder-loss 10-day continuity windows).
- **Single Manipulated Variable (`--think-scale`):**
  - **Arm A — Baseline (`--think-scale 1.0`):** `0.20` energy per usual answer.
  - **Arm B — Low Thinking Cost (`--think-scale 0.25`):** `0.05` energy per usual answer (`rules()` states `0.05` honestly).
  - Every other rule, prompt (`current` wording), model mix, and seed map stays identical within each pair.

### Staged Launch Commands (Always Stage Day 3 Gate First, Inside Docker!)

```bash
# Step 1: Stage Days 1-3 for Arm A (Baseline) and Arm B (Low-think) on seed 1752 with --relays
scripts/in_docker.sh python -m scripts.swarm.native.anything_run \
  --ground shared --live --words free --hands bare --crews --relays \
  --seed 1752 --days 3 --think-scale 1.0 --cap <approved_cap> --spend-approved

scripts/in_docker.sh python -m scripts.swarm.native.anything_run \
  --ground shared --live --words free --hands bare --crews --relays \
  --seed 1752 --days 3 --think-scale 0.25 --cap <approved_cap> --spend-approved

# Step 2: Run split Day-3 gate (exits non-zero if failed; do NOT resume on fail)
python -m scripts.swarm.native.coase_compare --gate outputs/native/sandbox-relays-crews-bare-free-live-shared-1752/game.json
python -m scripts.swarm.native.coase_compare --gate outputs/native/sandbox-relays-crews-bare-free-live-shared-1752-think25/game.json

# Step 3: Only if both pass, resume the exact saved morning 4 to --days 50 (no replay)
```

---

## 5. Prospective Split Day-3 Gate (Per World)

Checked via `python -m scripts.swarm.native.coase_compare --gate PATH_TO_GAME_JSON` (exits `0` on pass, `1` on fail):
1. **Exact opening days & readability:** Completed days `1, 2, 3`, with `window_unread == 0` and `window_lost == 0`.
2. **Minimum exposure:** At least `50` looks per day (any zero-look or low-exposure day fails for review).
3. **Morning 4 survival:** `>= 45 / 50` awake in the saved Morning 4 snapshot (and `>= 15 / 50` awake at every 10-day checkpoint thereafter).
4. **Format-refusal rate cap:** `format_per_100_looks <= 10.0` on each of Days 1–3 (absolute `format_refusals`, `state_refusals`, `state_per_100_looks`, and `unclassified_refusals` are all reported alongside as tracked outcomes, not stop triggers).

---

## 6. Single Pre-Registered Primary Outcome & Exploratory Metrics

With 3 matched pairs (`N = 3`), all 3 within-seed differences (`low − baseline`) agree in sign by chance 2/8 (25%) of the time under the null. To avoid multiple-testing cherry-picking across ~20 metrics, **exactly one primary outcome is pre-registered**:

- **Primary Endpoint (`primary_multi_contributor_payout_machines`):** Number of **new (non-starting) machines** from which at least **two distinct material contributors** received direct, unforced energy payouts by Day 50, requiring a positive built material contribution before each recipient's first qualifying payout (each machine counted once; individual payouts audited in the log).
- **Reporting rule:** Report all 3 individual within-seed paired differences (`low − baseline`) and their mean descriptively. If any run stops early, report both common-day matched comparisons and unavailable full-horizon outcomes separately — **never zero-fill missing days**.

### Secondary / Exploratory Outcomes (Descriptive Only)
- **Firms & market structure:** `enterprise_hubs`, `multi_builder_machines`, `partner_splits`, `co_funded`, `active_utilities`, `swaps`, `recurring_pairs`, `middleman_handovers`.
- **Capital & energy decomposition:** `matter_by_window` (Windows 1–5), `energy_in_machines_end`, exact `machine_energy_share` (`sum("by machine") / total_production`), and `social_vs_solo_looks` (social/dealing turns vs. solo turns).
- **Continuity & turnover:** `eligible_10d_wells`, `persisted_10d_wells`, `after_loss_producing`.
- **Delegation, credit & force baseline:** `orders_new` vs. `orders_cancellations`, `machines_ordered`, `machines_built_by_machines`, `loans_named`, `debt_payments_named`, `force_events`, `weapon_events`, `guard_events`, per-model activity, and split refusal rates.

---

## 7. Guardrails

- **Zero mid-run rule changes:** Both arms of every matched seed (`1752–1754`) run on one locked commit after the pre-`1752` idle-machine notice lands.
- **No cherry-picking & no silent pair mismatches:** `coase_compare.compare_pairs` enforces distinct seeds across pairs, identical founders & seat assignments within pairs, explicit scale ordering, and Crews revision 3.
- **Privacy & costs:** Keep private reasoning (`think`), raw API caches, and dollar cost ledgers off GitHub and out of `outputs/native/whole/` and static WORLD LAB exports.
