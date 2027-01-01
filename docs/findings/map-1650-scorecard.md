# Map 1650 Day-30 Quantitative Findings, Model Breakdown & Next-Phase Protocol

*Companion quantitative audit to [map-1650.md](map-1650.md) and [crews.md](../plans/crews.md). Generated from `outputs/native/whole/crews-bare-free-live-shared-1650.json` using `institutions_v2.py` (rev 2) and `crews_counts.py` on `main` (`917e724`).*

---

## 1. Executive Summary (Day 30 Final State)

Map 1650 (50 starting beings, 51 ever after 1 birth, 30 days, `--ground shared --live --words free --hands bare --crews`) completed all 30 days with **zero lost or unread answers** across 5,273 model turns (`answers_unread: 0`, `answers_lost: 0`).

| Metric (`institutions_v2` rev 2) | Day 30 Value | Notes |
|---|---:|---|
| Living / Awake / Dead | **45 / 34 / 6** | 34/50 awake (just above the 2/3 survival line set pre-run) |
| Energy held by beings | **363.82** | Down from 1,250 on Day 1; stabilized after Day 20 (334 → 364) |
| Energy Gini / Top-10 share | **0.698 / 74.5%** | Ten richest hold 271 of 364; richest tenth holds 38.9% |
| Energy stranded in machines | **200.0** | `#17` (73.75), `#3` (53.99), `#5` (42.51), `#9` (11.90), `#32` (6.35), `#34` (3.05) |
| Energy by source (30d total) | **1,786.83** | Hands 1,230.49 (68.9%), wind 247.07 (13.8%), coal 170.50 (9.5%), deep 127.02 (7.1%), sun 10.82 (0.6%), ground-by-machine 0.93 |
| Energy spent on thinking | **45%** | Of 2,503 energy used; staying awake 26%, gathering 20%, moving 9% |
| Matter built (10-day windows) | **377 → 236 → 64** | Sharp late-run capital freeze despite 200E in machines + 271E in top 10 |
| New machines begun / productive | **28 / 13** | 12 produced energy, 3 produced matter; 9 of 25 standing active on Day 30 |
| Swaps / Matter-for-energy swaps | **159 / 125** | 36 beings swapped; **65 pairs** exchanged energy for matter across spot + credit |
| Recurring supplier pairs / Enterprise hubs | **20 / 7** | 6 of 7 hubs built bought matter into machines (led by Mirt's coal firebox `#13`, 154.89E) |
| Pure middleman handovers | **66** | 16 intermediaries passed goods without a source of their own (67.31 clay, 34.75 salt, 30.48 sand, 28.26 stone) |
| Institutional lift leads (speech + pages) | **158** | 83 equity/share, 67 forward/delivery contracts, 7 brokerage, 1 transferable claim/IOU |
| Explicit loan handovers | **5** | 6.74E total (`Eir→Wold`, `Wisp→Vint`, `Kern→Nive`, `Mirt→Zane`, `Mirt→Crue`) |
| Crews orders given | **881** | 798 to own body, 16 machines ordered; **0** machines built by machines; **0** machine handovers to non-owners |

---

## 2. Per-Model Performance Breakdown (Major Diagnostic Finding)

Disaggregating Map 1650 Day 30 by model exposes a stark divergence in how models use the hourly `orders` mechanic, explaining much of both the **45% thinking tax** and the **high refusal rate**:

| Model | Seats | Alive | Awake | Mean Energy (Alive) | `look` (Thinking) | `orders` | `build`/`program` | `say` | `give` | `refused` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `kimi31pro` | 1 | 1 | 1 | **44.55** | 71 | 31 | 2 | 64 | 11 | **0** |
| `qwen4` | 11 | 10 | **10** | **10.20** | 972 | **293** | **98** | 677 | 198 | 171 |
| `deepseek41` | 9 | 9 | 8 | **8.79** | 813 | 228 | 39 | **1,001** | 377 | 111 |
| `inkling2mini` | 15 | 12 | 9 | **7.16** | **1,659** | **1** | 18 | 180 | 241 | 122 |
| `gptoss120b` | 11 | 10 | **4** | **1.54** | **1,382** | 252 | 3 | 337 | **424** | **414** |
| `gemma4` | 4 | 3 | 2 | **0.93** | 376 | 76 | **0** | 108 | 19 | 79 |

### Key Takeaways from the Model Split
1. **`inkling2mini` (30% of the world) virtually never delegates via `orders` (`1` order across 15 agents in 30 days).** Instead it consumed **1,659 thinking turns** (`31.5%` of all turns in the world) doing manual hour-by-hour acts, directly inflating the world's 45% thinking-energy share and suppressing autonomous body/machine throughput.
2. **`gptoss120b` generated 46.2% of all refused actions (`414 / 897`)**, completed only **3** builds in 30 days, and ended at **4/11 awake** (1.54 mean energy). Auditing its refusal categories is essential before scaling to 200-agent worlds.
3. **Institutional complexity came overwhelmingly from `qwen4`, `deepseek41`, and `kimi31pro`:**
   - `qwen4` drove capital formation (**98** builds, **293** orders, 10/10 living awake).
   - `deepseek41` drove market coordination and contracting (**1,001** messages — 42% of all world speech; 9/9 alive).
   - `kimi31pro` (1 seat — Vint) finished wealthiest (**44.55E**, **0** refused acts) and co-founded the working 50/50 capital-plus-labor windmill with Rook.

---

## 3. Three `institutions_v2.py` Scorecard Blind Spots Exposed by Map 1650

Comparing `institutions_v2.py` rev 2 output against the ground-truth stories in [map-1650.md](map-1650.md) reveals three measurement gaps that must be closed before multi-seed analysis:

1. **Capital + Labor Partnerships are misclassified as solo machines:**
   - Vint (capital: bought/hauled 20 stone) + Rook (labor: built & maintained the windmill) split output 50/50 (`4.18E` vs `4.14E`), yet `institutions_v2.py` logged the windmill as a 1-builder machine because only Rook executed `build`.
   - **Fix:** Add a `co_funded_machines` / `partner_split_machines` count detecting machines where a non-builder supplied ≥25% of built matter within 3 days of construction *and* shared ≥25% of withdrawals/payouts.
2. **Site-enhancement / public-goods machines score `0` output:**
   - Plum's 6-builder clay-regrowth machine (`#15`, backed by 15 agents) visibly increased clay regrowth (`7.7` vs `6.0` clay/day), yet scored `energy_produced: 0, matter_produced: 0` because `institutions_v2` only counts direct machine extraction.
   - **Fix:** Track active utility/regrowth/shelter machines (`grow`, `live`, `guard`) separately so multi-builder public goods are not counted as failed builds.
3. **Capital freeze & stranded machine energy are not surfaced in the scorecard:**
   - Map 1650 saw matter built fall **377 → 236 → 64** across 10-day windows while **200E** sat idle inside machines (e.g., Hode's `#5` holding 42.51E while Hode begged strangers for 0.5E).
   - **Fix:** Export `energy_in_machines_end`, `matter_built_by_10d_window`, and per-model refusal/order/build rates directly in `institutions_v2.py` (rev 3).

---

## 4. Clean Post-1650 Replication Protocol (`1751–1753`)

Map 1650 remains a **single contaminated pilot** (prompt wording changed after Day 3; first body orders did not start until Day 20; matter-rename bug spoiled 4 machines; body standing-order collections were unreported on the page). All four faults are now fixed on `main` (`63181ac` / `917e724`), alongside immediate force and differentiated weapons (`weapons.py` passed 98% on second try).

To move from single-map anecdotes to clean replication:
- **Run 3 clean 30-day Crews worlds (`1751`, `1752`, `1753`) on locked `main` (`917e724+`)** with zero mid-run rule changes:
  ```bash
  python -m scripts.swarm.native.anything_run \
    --ground shared --live --words free --hands bare --crews \
    --seed 1751 --days 30 --cap <approved_cap> --spend-approved
  ```
- **Pre-registered questions for `1751–1753`:**
  1. Do body activity reports eliminate Plum-style accidental accounting collapses on shared machines?
  2. Do immediate force and differentiated weapons yield real deterrence, enforcement, or weapon construction (vs. Map 1650's single mis-timed strike)?
  3. Do capital+labor equity splits (Vint+Rook) and supplier hubs (Mirt) replicate across seeds, and does lending emerge past Day 10?
  4. Does the Day 11–30 capital freeze persist once body orders work from Day 1, or is it structurally driven by the 45% thinking tax and `inkling2mini`/`gptoss120b` behavior?

---

## 5. WORLD LAB Viewer Status (`917e724`)

The interactive 3D console (`python -m scripts.swarm.native.console`) and serverless static HTML exporter (`scripts/swarm/native/console_page.py`) are ready for inspecting Map 1650 and live-tailing `1751–1753`, including:
- Zoom-aware industrial hub fan-out & hairline label separation (resolving crowded refinery pile-ups such as `(21,18)`).
- 1-click **Watch mode** (`V` / `Esc`) for ~89% unobstructed full-globe spectating.
- Dry mineral micro-terrain + worn `ways` footpaths and industrial work pads (**Paths** toggle; strictly no water).
- Toggleable on-globe speech & handover callouts (**Talk** toggle) during hour-by-hour playback.
