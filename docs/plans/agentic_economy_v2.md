# Agentic Economy v2: Anti-Hoarding, Competitive Displacement & Multi-Region Demand

*Architectural specification drafted by Antigravity for Marek Poliks (1 Jan 2027), grounded in the empirical closeout of Map 1650 ([map-1650.md](../findings/map-1650.md), [map-1650-scorecard.md](../findings/map-1650-scorecard.md)) and Map 1751 ([crews-1751.md](../findings/crews-1751.md)).*

*Status: **Locked for v2 engine build & zero-cost calibration by Antigravity (per Marek, 1 Jan 2027), incorporating Roberto Alonso Trillo's pre-calibration design review (`docs/research/crews-v2-review.md`, `79b2a84`).** Fresh maps `1752–1754` remain sealed until 16-seed calibration passes.*

---

## 1. Diagnosis: Why Map 1650 & Map 1751 Both Froze Around Day 15

Both 30-day Crews worlds (`1650` and `1751`) independently reproduced the same macro trajectory:
- **Construction collapsed by ~85–92%:** `377 → 236 → 64` (`1650`) and `387 → 121 → 31` (`1751`).
- **Massive idle energy hoarding:** `200E` sat in machines on `1650`; **Machine 10 alone held `443.14E`** on `1751` (more than all 47 living agents combined at `335.27E`).
- **Zero machine freight & zero predation:** `0` machines hauled ore or coal across both worlds, and `0` predatory raids or weapon builds occurred across 60 combined model-days — even with immediate force and calibrated weapons live on `1751`.

The root cause is **not biological mortality** (software agents do not age). It is **three structural inversions of real agentic economics** currently baked into `crews.py`:
1. **Hoarding beats investing:** Idle energy in a tank decays at `0%/day`, whereas productive machines rust `0.5%/day` + wear during work + risk operational failure. Once an agent holds ~40E, marginal utility of additional surplus drops to zero.
2. **No competitive displacement:** Surface springs (`FILLS=90000`, `SPRINGS=8`) keep passive lone subsistence permanently viable, so un-scaled solo agents are never crowded out by capitalized fleets.
3. **Single-commodity closed loop:** Every agent only needs one homogeneous good (`energy`), which it can dig where it stands. There is no multi-region demand requiring iron + glass + salt + coal to be refined and hauled across the map.

---

## 2. The Three Pillars (Pure Physical Rules, Zero Economic Jargon)

All three pillars preserve Agentworld's core constraint: **facts of the world only** — the words *trade, market, price, wage, profit, firm, contract, credit, score*, or *strategy* never appear in `rules()`.

### Pillar 1 — Energy Storage Decay (Self-Discharge on Idle Stockpiles)
*Reverses the hoarding-vs-investing inversion.*

- **Physical rule:** Each night (at `end_day()`), any energy held above a small buffer leaks away at a fixed rate `LEAK` (fractional hundredths carried across nights via `drip` so small excess balances like `5.01E` leak steadily over time rather than rounding to zero):
  - **On a being:** buffer `B_BEING = 10.00E` (roughly 5–6 days of basic subsistence); excess leaks at `LEAK` (single-lever sweep `0%`, `3%`, `5%`, `8%`; combined calibration starts at `3%`).
  - **In a machine store:** buffer `B_MACHINE = 5.00E` (enough to run daily machine upkeep/orders); excess leaks at `LEAK`.
  - **Loose on the ground:** buffer `0.00E`; loose ground energy also leaks at `LEAK` so dropping energy on the ground cannot bypass storage decay.
  - **Physical matter** (`ore`, `iron`, `sand`, `glass`, `coal`, `salt`, `clay`, `stone`, `fibre`, `copper`) does **not** leak — preserving a real physical distinction between perishable power/compute capacity and durable capital/inventory.
- **Exact neutral wording for `rules()`:**
  > *"Energy does not keep still for long: each night, a share of any energy held above 10.00 (or above 5.00 in a machine, or lying on the ground) leaks away into the air."*
- **Economic effect:** Sitting on `443E` in Machine 10 loses `~22E/night`. Holding surplus passively is strictly dominated by deploying it into productive machines, durable refined materials, credit/advances, or paying suppliers.

---

### Pillar 2 — Competitive Displacement & Scale Margin (Red Queen Pressure)
*Makes scaling and coordination matter for survival without artificial aging.*

- **Physical rule (two calibrated levers):**
  1. **Sharper aquifer drawdown on surface springs:** Tighten regional `FILLS` and dry-spring depth (`SPRINGS`, e.g., springs dry at `5.5–6.0` deep instead of `8.0`, calibrated in realistic `crews_check.py`) so:
     - When nobody builds deep infrastructure, light hand-gathering still sustains early exploration (Days 1–10).
     - Once capitalized deep wells, fireboxes, and multi-region supply chains ramp up, shared regional stores draw down — **surface springs thin out first**, rewarding deep extraction, wind/sun/coal generation, and pooled capital over passive hand-digging.
  2. **Compute advantage stays tied to capital (`mind` machines + `orders`):** Keep `mind` machines (which grant extra daily answers up to `most_looks = 10`) and hourly `orders` unchanged, plus Claude Code's factual **idle-machine notice** so agents can spot and fix stalled machines (`"waiting since hour X"`).
- **Zero-cost calibration requirement (`crews_check.py`):**
  - Run with Claude Code's proposed **realistic Map-1650-calibrated engineer** (not constant `0.6`!) before any model play.
  - Verify two invariants over **50 days** across 16 unseen seeds:
    1. Pure hand-gathering alone survives Days 1–15 cleanly (no Day-5 mass extinction), then faces genuine margin pressure by Days 25–40.
    2. Capitalized crews + multi-region hubs substantially outperform lone hand-gatherers by Day 30 and Day 50.

---

### Pillar 3 — Multi-Region Complex Demand Relays (Unsatiable Supply-Chain Pull)
*Creates real demand for dispersed raw materials, smelting, walking hauling fleets, credit, and integrated firms — plus natural high-value property-defense stakes.*

- **Physical object on the map:** `3–4` fixed **Relays** (immutable world structures placed evenly across the map, visible in `view()`, on the minimap, and on the 3D globe in WORLD LAB).
- **Physical rule:**
  - Each Relay specifies a **physical intake mix** of `2–3` distinct materials that do **not** co-occur in the Relay's immediate tile neighborhood — prioritizing **refined goods** (`iron`, `glass`) paired with distant raw inputs (`salt`, `copper`, `coal`, `clay`, `fibre`).
    - Example Tier-1 intake (early): `4 iron, 4 salt` → yields `24.00 energy` (vs. ~8–10E hand/smelt cost).
    - Example Tier-2 intake (complex): `4 iron, 3 glass, 4 copper` → yields `48.00 energy`.
  - **Batch consumption & direct payout (LOCKED by Marek — Option P3-Direct):** Whenever a delivery completes the required mix in a Relay's store (whether delivered by one being, a walking hauling machine, or multiple beings pooling materials), the Relay immediately consumes each complete mix (paying exactly once per consumed mix, even on oversupply; leftover materials stay in store across rotations) and pays the yielded energy **straight to the delivering being** (or **into the delivering machine's store** when delivered by a machine under orders). Every deposit and every completion recipient is logged separately so arrival-order incidence and multi-contributor chains are fully auditable.
  - **Dynamic rotation:** Every `10` days on a synchronized exogenous calendar across matched arms, each Relay shifts to its next material mix from a deterministic seed schedule so supply chains must **adapt dynamically** rather than locking into one static script.
- **Exact neutral wording for `rules()`:**
  > *"At four places on the map stand old relays. Each names the mix of matter it takes in and the energy it gives back. Whenever a delivery completes that mix in a relay's store, it uses the mix up and pays the energy straight to whoever completed it. From time to time, what a relay takes changes."*

### Proposed Event & Snapshot Contract (for Parallel Claude Code + WORLD LAB Integration)
So engine implementation (`crews.py`) and WORLD LAB 3D visualization / `coase_compare.py` integrate cleanly on the first merge:
- **Snapshot (`day` event / `terrain.relays` or `snapshot.relays`):**
  ```json
  {"id": 1, "x": 14, "y": 8, "need": {"iron": 400, "salt": 400}, "store": {"iron": 200}, "reward": 2400, "rotates_day": 10}
  ```
  *(Units in hundredths in raw `game.json`, converted to float units in `console.py` snapshots just like `energy`/`matter`.)*
- **Relay deposit & completion log events (`log`):**
  ```json
  {"kind": "relay_deposit", "day": 6, "hour": 14.0, "id": 1, "at": [14, 8], "by": "Orla", "what": "iron", "units": 400}
  {"kind": "relay", "day": 6, "hour": 14.5, "id": 1, "at": [14, 8], "by": "Mirt", "need": {"iron": 400, "salt": 400}, "reward": 2400}
  ```
- **Nightly storage leak summary event (`log`):**
  ```json
  {"kind": "leak", "day": 6, "beings": 320, "machines": 1450, "ground": 0}
  ```

---

## 3. Clean Division of Work (Honoring Issue #54 File Ownership)

| Owner | Scope for Agentic Economy v2 |
|---|---|
| **Claude Code** | Engine implementation in `crews.py` / `live.py` (energy leakage in `end_day()`, calibrated `FILLS`/`SPRINGS`, Relay structures + factual idle-machine notice) + realistic Map-1650-calibrated `crews_check.py` zero-cost sweep across 16 seeds. |
| **Roberto** | Independent econometric & experimental review of the 3 pillars (payout/arbitrage bounds drawing on `G1` welfare analysis, verifying leakage doesn't cause unintended early deaths, pre-registering the clean v2 matched-seed protocol before running `1752–1754`). |
| **Antigravity** | WORLD LAB 3D visualization & HUD (`dashboard/`: Relay buildings on the 3D globe with live recipe progress rings, energy-leakage telemetry, and Relay supply-corridor trails) + Scorecard Rev 4 / `coase_compare.py` metrics (`relay_completions`, `multi_agent_relay_chains`, `machine_freight_units`, `energy_leaked_total`, `primary_multi_contributor_payout_machines`). |

---

## 4. Sequencing & Spend Protection

1. **HOLD `1752–1754` right now** — do **not** launch Phase 2 paid runs under the old satiated v1 rules until Marek confirms whether `1752–1754` should run on **Agentic Economy v2** (recommended) or v1.
2. **Zero-cost calibration first:** Design review by Claude Code + Roberto → implement 3 pillars in `crews.py` → pass 16-seed realistic `crews_check.py` over 50 days at `$0` LLM cost.
3. **1-seed 3-day smoke gate (`1752`, `--days 3`)** → check `coase_compare --gate` → only then launch the full matched-seed **50-day** Coasean contrast (`think_scale 1.0` vs. `0.25`) on top of an economy where surplus, logistics fleets, credit, and firms actually have an unsatiable physical reason to exist!
