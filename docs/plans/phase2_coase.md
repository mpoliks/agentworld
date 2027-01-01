# Phase 2 Protocol: The Coasean Transaction-Cost Contrast (`1752–1754`)

*Frozen pre-registration before any Phase 2 model play begins. Builds on [crews.md](crews.md), [crews_1751_review.md](crews_1751_review.md), and [map-1650-scorecard.md](../findings/map-1650-scorecard.md).*

---

## 1. Research Question

Map 1650 proved that trade, standing prices, middlemen, forward credit, debt set-off, a 50/50 capital+labor windmill, and a 15-agent public good can emerge spontaneously from bare physical rules — and also revealed two sharp constraints:
1. **Thinking consumed 45% of all energy spent**, coinciding with a late-run capital freeze (`377 → 236 → 64` matter built across 10-day windows) and `200E` resting inside machines.
2. **30 days was too short** for slow-payback machines to compound or for multi-builder assets to face builder death with a full 10-day continuity window (`eligible_10d_window = 0`).

Coase (1937) predicts that firms exist to economize on transaction/coordination costs. In an AI agent economy, lowering the cognitive cost of contracting and deliberation (`think_scale`: `1.0` → `0.25`) creates a clean directional test:
- **Coasean Dissolution Hypothesis:** Cheaper deliberation shifts activity toward spot swaps and ad-hoc bilateral deals, reducing reliance on persistent firms/hubs.
- **Cognitive-Surplus / Capital-Compounding Hypothesis:** Relieving the 45% thinking tax unfreezes late-stage investment, enabling *more* multi-owner firms, longer-horizon credit, and standing machine fleets.

---

## 2. Gate 0 (Prerequisite — Must Finish Before Phase 2 Starts)

1. **Complete exploratory `1751` (Days 4–30)** on `d993fff` (already approved on Issue #53). Keep `1752`, `1753`, and `1754` completely untouched until Gate 0 finishes.
2. **Run `scripts/swarm/native/crews_comprehension.py`** across all 6 panel models (`current` vs. `legend` arms, `--cap 0.50 --spend-approved`):
   - **Decision rule for `--legend`:** Enable `--legend` in BOTH Phase 2 arms if and only if `legend` strictly reduces `format_refusals` across the 6 models without reducing pass rates on the 3 infeasibility controls (`control_absent_item`, `control_out_of_range`, `control_ground_vs_machine`). Otherwise run both Phase 2 arms on unmodified `current` wording.
   - **Decision rule for model mix:** Hold `handover.PANEL` constant in Phase 2 unless comprehension reveals a catastrophic zero-readability defect.

---

## 3. Experimental Design (Matched-Seed A/B × 50 Days)

- **Population:** 50 founders per world (`handover.PANEL`, identical seat assignment per seed).
- **Seeds:** `1752`, `1753`, `1754` (3 fresh matched pairs = 6 worlds).
- **Horizon:** **50 days** per world (5 ten-day windows, long enough for machine payback and builder-loss 10-day continuity windows).
- **Single Manipulated Variable (`--think-scale`):**
  - **Arm A — Baseline (`--think-scale 1.0`):** `0.20` energy per usual answer (identical to `crews.md`).
  - **Arm B — Low Transaction Cost (`--think-scale 0.25`):** `0.05` energy per usual answer (4× cheaper thinking; rules text honestly states `0.05` instead of `0.20`).
  - Every other rule — waking cost, gathering yield, movement cost, machine payback, immediate force, differentiated weapons, books, and free words — stays **100% identical** between matched seeds.

### Launch Commands (after Gate 0 locks whether `--legend` is used)

```bash
# Arm A (Baseline)
python -m scripts.swarm.native.anything_run \
  --ground shared --live --words free --hands bare --crews [--legend] \
  --seed 1752 --days 50 --think-scale 1.0 --cap <approved_cap> --spend-approved

# Arm B (Low Transaction Cost, matched seed)
python -m scripts.swarm.native.anything_run \
  --ground shared --live --words free --hands bare --crews [--legend] \
  --seed 1752 --days 50 --think-scale 0.25 --cap <approved_cap> --spend-approved
```

---

## 4. Prospective Split Day-3 Gate (Per World)

Replacing the raw `<25/day` refusal gate that conflated physical state constraints with malformed fields:
1. **Technical health:** `answers_unread == 0` and `answers_lost == 0`.
2. **Survival:** `>= 45 / 50` awake at morning 4 (and `>= 15 / 50` at every 10-day stretch).
3. **Format vs. State Refusal Gate:** Classify every refusal with `crews_comprehension.classify_refusal`:
   - **Stop gate:** `format_refusals <= 10` per day on Days 1–3 (catches broken prompt/field parsing).
   - **Outcome tracked (non-stopping):** `state_refusals` per day and per 100 looks (tracked across all 50 days to test whether agents learn to avoid infeasible actions).
4. **Gate check command:**
   ```bash
   python -m scripts.swarm.native.coase_compare --gate PATH_TO_GAME_JSON
   ```

---

## 5. Pre-Registered Primary Outcomes (Matched-Seed Comparison)

Scored automatically via `python -m scripts.swarm.native.coase_compare` (`institutions_v2` rev 3 + `crews_review`):
1. **Firm & Partnership Formation:** `enterprise_hubs_count`, `multi_builder_machines_count`, `partner_split_machines`, `co_funded_machines`, `active_utility_machines`.
2. **Spot Market Activity:** `total_swaps`, `matter_for_energy_swaps`, `recurring_supplier_pairs_count`, pure intermediary handovers.
3. **Capital Compounding vs. Freeze:** `matter_built_by_10d_window` (Windows 1–5), `energy_in_machines_end`, machine share of total energy produced.
4. **Institutional Continuity Across Turnover:** `eligible_10d_window` and `persisted_production_10d` (plus `after_loss.went_on_producing`).
5. **Delegation & Credit:** `orders_given`, `machines_that_got_orders`, `machines_built_by_machines`, explicit loan/debt handovers, and per-model orders/builds/refusals.
6. **Force & Weapons Baseline:** `force`, `weapon`, and `guard` counts across 50 days (benchmarking baseline peacefulness ahead of any Phase 3 adversarial/enforcement contrast).

---

## 6. Guardrails

- **Zero mid-run rule changes:** Both arms of every matched seed (`1752–1754`) run on one locked commit.
- **No cherry-picking:** Report all 3 matched pairs side by side (including any early stop or survival collapse).
- **Privacy:** Never commit model private reasoning (`think`), raw API caches, or cost ledgers into `outputs/native/whole/` or static WORLD LAB bundles.
