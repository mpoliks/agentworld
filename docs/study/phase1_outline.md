# Phase 1 Empirical Study — Working Outline

**Working title:** *Emergent Institutions in Open-Physics Agent Economies: Firms, Credit, Lift, and Cognitive Stratification Without Prescribed Markets*
**Target venues:** Methods preprint (arXiv / SocArXiv) + Antikythera long-form companion piece.
**Scope lock:** 31 December 2026 (`docs/plans/handover.md`, `docs/plans/bare_hands.md`).
**Primary authors / operators:** Marek Poliks (`main`), Roberto Alonso Trillo (`ws/H6-world-lab`, independent QA & World Lab).

---

## 1. The Question

When AI agents transact at near-zero communication cost while physical goods and energy remain scarce and localized, what economic institutions do they actually construct without being prompted or handed institutional menus?

Specifically, we hold two linked hypotheses against an open-physics baseline:
1. **Firms & persistence (Coase / Krier):** Do cheap words dissolve coordination hierarchies into spot exchanges, or do physical scale thresholds and rivalry push agents to build multi-party enterprises, lock-shared capital, and recurring supply chains?
2. **Credit & lift (Bratton / Poliks & Trillo):** Do agents invent written debt, multi-party clearing (set-off and deposits), equity shares, and higher-order claims on claims — or does activity stay pinned to hand-to-mouth survival?

**Why open physics rather than prescribed games:** Earlier parametric simulations (`engine/`) stipulated folding propensities rather than deriving them, while structured rulebook games (`valley`, `transition`, `firms`) either baked the outcome into rules or gave agents no reason to need one another (`docs/plans/handover.md`). Here, the rules describe only physical constraints — land, matter, groundwater rivalry, wear, 24-hour turn timing, and free public writing — with no words for prices, firms, credit, or contracts.

---

## 2. Methods & Pre-Registration Discipline

### 2.1 World lineage & physics progression
| Stage | Plan | Key physical change | Pre-run check |
| --- | --- | --- | --- |
| `anything` / `written` | `docs/plans/anything.md` | LLM-judged machines (no recipe table); persistent books | DeepSeek engineer test (97% on held-out designs) |
| `shared_ground` | `docs/plans/shared_ground.md` | Shared regional groundwater store; surface springs fall as deep store drains | `shared_check.py`, 4th run after Roberto's Rule 3 audit (`outputs/native/shared_check.json`) |
| `real_time` | `docs/plans/real_time.md` | 24-hour intra-day clock; same-day settlement | 40-map scripted deal check (1 day vs. 3–5 days) |
| `free_words` | `docs/plans/free_words.md` | Zero-cost public writings, search, remote named speech; 200 beings on 57×57 map | 16-map survival & scale check (`967–982`) |
| **`bare_hands`** *(confirmatory)* | `docs/plans/bare_hands.md` | Caps manual energy digging at 1.80 (no practice fortune); removes headcount-scaling on helper machines | `bare_check.py`, 3/3 rules on held-out maps `4001–4016` (`outputs/native/bare_check.json`) |

### 2.2 Model panel & cognitive stratification
Six hosted model families in fixed proportions per 50 seats (`scripts/swarm/native/handover.py`):
- `inkling2mini` (30%), `qwen4` (22%), `gptoss120b` (22%), `deepseek41` (16%), `gemma4` (8%), `kimi31pro` (2%).
- At `--people 200`, the exact same proportions scale 4× (60 / 44 / 44 / 32 / 16 / 4).
- **Pre-registered cognitive-tier diagnostic:** Map `1600` revealed stark stratification (`gptoss120b` wrote 0 public lines, built 0 machines, accounted for 40/84 sleep events, and transferred −45.4 energy and −256.1 matter net out). We keep the 6-model panel fixed for `1701–1703` to preserve zero-confound comparability with `1601–1603`, report per-model `panel_diagnostics` automatically, and reserve a homogeneous strong-panel sensitivity check if enterprises depend primarily on weaker-model counterparties.

### 2.3 Pre-registered v2 institutional scorecard (`scripts/swarm/native/institutions_v2.py`)
1. **Revised continuity:** Preserves Roberto's strict `GROUND.md` count (≥2 surviving original builders withdrawing directly within 10 days of a builder loss) alongside machine persistence, single-builder withdrawals, non-builder withdrawals, indirect downstream energy transfers, and late-loss censoring.
2. **Firms & enterprises:** Multi-builder machines, lock-shared machines, matter-for-energy swaps and price dispersion (median & IQR), recurring supplier–buyer pairs (≥2 days), and enterprise hubs (productive new machine owners sourcing matter from ≥2 distinct suppliers).
3. **Credit & clearing:** Spoken/written debt-claiming pairs, physical matter-then-energy repayment timing, and multi-party set-off / deposit candidates (bounded manual audit with exact day/agent excerpts).
4. **Lift (claims on claims):** Automated candidate detection + manual audit across equity/shares, transferable obligations/IOUs, forward delivery contracts, and brokerage/spatial arbitrage margins.
5. **Panel diagnostics:** Per-model survival, wealth, public writing, machine building, and net energy/matter transfer balances.

### 2.4 Reproducibility, audit trail, and cost ledger
- Plain event histories exported via `scripts/swarm/native/whole_record.py` → `outputs/native/whole/<name>.json`.
- Sanitized cost & provenance ledgers automatically emitted per day and exported to `outputs/native/costs/<name>.cost.json` via `scripts/swarm/native/cost_ledger.py` (reconciling `ledger.jsonl` look + engineer/judge spend, tokens, unread rates, commit SHA, stop reason; zero keys or provider IDs).
- Independent adversarial verification by Roberto Alonso Trillo on `ws/H6-world-lab`.
- All tables generated reproducibly via `python -m scripts.swarm.native.study_report ...`.

---

## 3. Diagnostic Pilot Findings (Maps 1501, 1600, 1601–1603)

*Closed 31 December 2026 prior to the `bare_hands` pivot.*

- **Map `1600` (50 beings, 30 days, `free_words`, wording clarified days 6 & 11):**
  - 97 matter-for-energy swaps across 37 traders; 15 recurring supplier pairs; 1 enterprise hub (`Usk`, `deepseek41`, 287.89 deep energy, 7 suppliers, lock shared with 3 others).
  - Written loan terms with receipts (`Vint` / `Jarl` / `Goss` / `Hode`), unpaid debts, and three-party debt set-off with third-party deposit (`Zinc` / `Zeld` / `Usk`, day 28).
  - Wealth concentrated rapidly (Gini `0.673`, top-10 share `67.5%`), driven both by solo spring diggers (2,887 hand energy vs. 438 deep machine energy) and cognitive-tier asymmetry (`gptoss120b` net −45.4 energy / −256.1 matter).
- **Maps `1601–1603` (200 beings, `free_words` at rev `756ee34`, verified on `ws/H6-world-lab`):**
  - `1602` completed 100 days (44,487 readable decisions): 12 multi-builder productive deep wells, 5 builder losses (3 late-censored, 2 full 10-day windows), **0** strict `GROUND.md` passes.
  - `1601` (paused day 85) and `1603` (paused day 92) demonstrated *why* direct-builder withdrawal alone is too narrow: `1601` well 67 (55.0 energy retained over 10 nights) and `1603` well 15 (20.2 energy retained; 1 builder withdrew 3, an outsider withdrew 50) continued producing after builder deaths without meeting the 2-original-builder direct-withdrawal bar.
  - Closed as diagnostic pilots because manual spring digging still dominated deep extraction.

---

## 4. Confirmatory Study Results — `bare_hands` (`1701–1703`)

*To be populated automatically from `scripts/swarm/native/study_report.py` once `1701–1703` complete (plus optional matched control arm).*

- **Table 1:** World overview, survival, Gini, hand vs. deep energy, unread rate, and reconciled USD spend (`study_report.py` §1 & §6).
- **Table 2:** Revised continuity funnel across `1701–1703` vs. `1601–1603` (`study_report.py` §2).
- **Table 3:** Emergent firms, lock sharing, recurring supplier chains, enterprise hubs, and price dispersion (`study_report.py` §3).
- **Table 4:** Credit repayment, default, set-off/deposits, and manually audited lift instances (`study_report.py` §4).
- **Table 5:** Model-tier panel stratification (`study_report.py` §5) + qualitative case traces.

---

## 5. Discussion, Limitations & Phase 2 Roadmap

- **What this study can claim:** Under purely physical rules with zero institutional prompting, whether and how multi-model societies generate durable enterprises, credit, clearing, and transferable claims — and how strongly outcomes stratify by model capability tier.
- **What this study cannot claim:** Three 200-agent worlds show existence, mechanisms, and cross-seed consistency, not population-wide base rates. Causal attribution of rivalry vs. bare hands requires the matched `--ground apart` / `free_words` comparison arm.
- **Explicitly deferred to Phase 2 (`docs/plans/handover.md`):** Pre-existing inherited firms at day 1, ~8 nations with governors/money/lobbying, non-hunger stakes (memory/copies/dependents), human-participant takeover forks (`ws/H6-world-lab`), and the *Alpha Centauri*-style interactive HUD.
