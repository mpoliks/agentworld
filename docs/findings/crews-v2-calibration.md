# Agentic Economy v2 · Zero-Cost Calibration Report (16 Seeds × 50 Days)

*1 January 2027 · Issue #55 · Engine commit pending push · Data: `outputs/native/crews_v2_calibration.json` · Harness: `scripts/swarm/native/crews_v2_calibrate.py`.*

**Zero LLM spend · Fresh maps `1752–1754` remain sealed.** All `704` simulated runs (`16` calibration maps `5101–5116` × `10` arms × `4–5` strategies × `50` days) passed `Sandbox.audit()` dawn-to-dawn conservation across beings, machines, ground tiles, and Relays, plus exact Relay energy-creation reconciliation (`24E × Tier-1 + 48E × Tier-2` scaled by `relay_payout_scale`).

---

## 1. Protocol & Map-1650-Calibrated Engineer

Following `docs/research/crews-v2-review.md` (`79b2a84`) and Issue #54:
- **Realistic engineer efficiencies** (instead of flat `0.60`): `dig 0.55`, `go 0.55`, `deep 0.55`, `wind 0.55`, `sun 0.45`, `fire 0.55`, `build 0.50`.
- **Single-lever sweeps** on the same 16 calibration maps (`5101–5116`), 50 days:
  - Storage decay: `0%`, `3%`, `5%`, `8%` (buffers `10.00E` beings / `5.00E` machines / `0.00E` ground, fractional hundredths carried across nights via `_drip_key`).
  - Spring depth: `SPRINGS = 8` vs `6` at `FILLS = 90,000`.
  - Aquifer refill: `FILLS = 90,000` vs `75,000` at `SPRINGS = 8`.
- **Combined v2 arms:** `leak 3%` and `5%` + `FILLS = 90,000` + `SPRINGS = 6` + `4` Relays on a synchronized 10-day exogenous rotation calendar (`relay_payout_scale` = `0.0`, `0.5`, `1.0`).
- **Matched strategies:** `hand` (100% hand-only), `wind` (wind + surface digging, no deep wells), `crew6` (6 owners with deep wells + walking crews, 44 hand-gatherers), `crews_all` (all eligible beings running crews), and `relay_all` (crews that also smelt and deliver needed inputs to nearby Relays).

---

## 2. Summary Results (16-Seed Means, Day 50)

### Single-Lever Sweeps

| Arm | `hand` awake d50 (min) | `hand` d1–15 Δ min (flags >10pp) | `hand` wealth (p25) | `wind` awake d50 | `crew6` owner vs non-owner | `crews_all` awake d50 (min) | `crews_all` machE end | `crews_all` leaked (50d) | `crews_all` store fill |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `v1_baseline` (`0%, 90k, s8`) | `0.994` (`0.92`) | `+0.0pp` (`0`) | `+23.0` (`+11.7`) | `0.975` | `+176.5` vs `+21.7` | `0.969` (`0.84`) | `922.7E` | `0.0E` | `0.789` |
| `leak_3pct` (`3%, 90k, s8`) | `0.991` (`0.92`) | `+0.0pp` (`0`) | `-0.7` (`-6.7`) | `0.969` | `+107.4` vs `-1.6` | `0.961` (`0.86`) | `725.1E` | `2,118.0E` | `0.790` |
| `leak_5pct` (`5%, 90k, s8`) | `0.981` (`0.86`) | `+0.0pp` (`0`) | `-6.6` (`-10.6`) | `0.965` | `+81.7` vs `-7.3` | `0.955` (`0.86`) | `675.8E` | `2,826.1E` | `0.791` |
| `leak_8pct` (`8%, 90k, s8`) | `0.978` (`0.88`) | `+0.0pp` (`0`) | `-10.5` (`-13.0`) | `0.961` | `+57.6` vs `-11.1` | `0.950` (`0.84`) | `630.0E` | `3,414.4E` | `0.793` |
| `springs_6` (`0%, 90k, s6`) | `0.993` (`0.92`) | `+0.0pp` (`0`) | `+21.1` (`+7.6`) | `0.976` | `+173.5` vs `+19.3` | `0.963` (`0.84`) | `932.0E` | `0.0E` | `0.796` |
| `fills_75k` (`0%, 75k, s8`) | `0.993` (`0.92`) | `+0.0pp` (`0`) | `+22.0` (`+9.1`) | `0.976` | `+153.0` vs `+20.7` | `0.970` (`0.84`) | `855.3E` | `0.0E` | `0.770` |

### Combined v2 Arms (`FILLS = 90,000, SPRINGS = 6, 4 Relays, 10-Day Synchronized Rotation`)

| Arm | `hand` awake d50 (min) | `hand` p25 wealth | `crew6` owner vs non-owner | `crews_all` awake d50 (p25 wealth) | `relay_all` awake d50 (min, d1–15 flags) | `relay_all` completions (50d) | `relay_all` payout (50d) | `relay_all` leaked (50d) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `v2_3pct_s6_r0` (`3%, 0×`) | `0.984` (`0.90`) | `-8.8` | `+105.4` vs `-2.9` | `0.946` (`+4.3`) | `0.948` (`0.76`, `0` flags) | `3.8` | `0.0E` | `942.1E` |
| `v2_3pct_s6_r05` (`3%, 0.5×`) | `0.984` (`0.90`) | `-8.8` | `+105.4` vs `-2.9` | `0.946` (`+4.3`) | `0.955` (`0.76`, `0` flags) | `4.3` | `51.8E` | `948.6E` |
| **`v2_3pct_s6_r10` (`3%, 1.0×`)** | **`0.984` (`0.90`)** | **`-8.8`** | **`+105.4` vs `-2.9`** | **`0.946` (`+4.3`)** | **`0.954` (`0.80`, `0` flags)** | **`4.4`** | **`106.5E`** | **`970.7E`** |
| `v2_5pct_s6_r10` (`5%, 1.0×`) | `0.973` (`0.86`) | `-12.2` | `+80.2` vs `-8.3` | `0.943` (`-0.8`) | `0.945` (`0.76`, `0` flags) | `3.9` | `93.0E` | `1,295.1E` |

---

## 3. Key Calibration Findings

1. **Zero early-mortality shock (`0` maps flagged >10pp on Days 1–15 across all 10 arms):**
   - Both `hand` and `wind` stay at `1.000` awake on Days 1–15 and `0.984` / `0.960` awake on Day 50 under `v2_3pct_s6_r10` (`49.79` and `49.42` awake resident-days per initial resident out of 50; `0` dry region-days in baseline). Baseline scarcity never causes premature collapse.
2. **`3%` storage decay eliminates passive hoarding cleanly; `5%`–`8%` push bottom-quartile capitalized crews negative:**
   - Under `v1_baseline`, passive `hand` accumulates `+23.0E` (`p25 +11.7E`) and starter machines accumulate `449.9E` idle.
   - Under `v2_3pct_s6_r10`, passive `hand` wealth falls to **`-1.7E`** (`p25 -8.8E`, `98.4%` awake — survivable but non-accumulating), idle starter-machine reserves drop `53%` (`449.9E → 209.5E`), `crews_all` leaks `1,990.3E` over 50 days while keeping **`p25_wealth = +4.3E`** and **`94.6%` awake**, and `crew6` capitalized owners outperform non-owners by **`+108.3E`** (`+105.4` vs `-2.9`).
   - At `5%` (`v2_5pct_s6_r10`), `crews_all` `p25_wealth` turns slightly negative (`-0.8E`), and at `8%` it drops to `-3.6E`. **`3%` is the cleanest lock.**
3. **Relay recipe calibration caught a real Day-1 bottleneck:**
   - In an initial sweep where *all* Tier-1 and Tier-2 Relays required refined `iron`/`glass` (`4.00` units = `~10.9 ore + 3.6 coal` at `0.55` furnace efficiency) on a 10-day clock, scripted players completed only `0.1` batches in 50 days because smelters didn't come online fast enough before rotation.
   - Splitting into **Tier-1 cross-region raw pairs (`4 + 4` raw → `24E`)** and **Tier-2 refined + cross-region raw (`3 iron/glass + 4 raw` → `48E`)** lifted uncoordinated scripted completions to **`4.4` per map (`106.5E` paid)** at `1.0×` (vs `4.3` / `51.8E` at `0.5×`, `3.8` / `0E` at `0×`) with **`95.4%` awake (`min 0.80`)** and `0` early flags. Coordinated LLM teams trading across regions and using hauling machines have large upside above that scripted floor.
4. **Conservation & unit invariants verified:**
   - Dedicated unit suite (`engine/tests/test_native_crews_v2.py`) passed all 5 edge-case tests from `docs/research/crews-v2-review.md`: `5.01E` fractional carry over 100 nights, ground-energy leakage, static `443.14E` machine leak math, P3-Direct `"0.01 salt"` arrival-order reversal + machine-store custody, oversupply / carryover across rotation / zero-payout control, RNG isolation across matched arms, and zero-jargon neutral `rules()`.

---

## 4. Recommended Lock for `V2_DEFAULTS` (Ready for `1752` Smoke Gate)

- `leak_rate = 0.03` (`being_buffer = 1000` / `10.00E`, `machine_buffer = 500` / `5.00E`, `ground_buffer = 0` / `0.00E`)
- `fills = 90000`, `spring_depth = 6`
- `n_relays = 4`, `relay_rotate_days = 10`, `relay_payout_scale = 1.0` (Tier-1 raw pairs `24E`, Tier-2 refined+raw `48E`, Option P3-Direct)
- Fresh maps `1752–1754` remain sealed pending Roberto's sign-off on this calibration table and Marek's green light for the 3-day `1752` smoke gate.
