# Context-Preservation Arm (`memory_horizon` & `mortal_cycle`)

Opt-in, default-off physical treatment levers in [`open_world.py`](../../scripts/swarm/native/open_world.py) designed to test **Primavera De Filippi's OpenClaw context-preservation hypothesis**: do agents organically invent persistent shared entities (steles, vaults, co-locked ledger machines, onboarding charters) when **individual context is perishable while external artifacts stay durable**?

## 1. Motivation

In baseline Open World v3 (`memory_horizon=None`, `mortal_cycle=None`), the incentive structure is the exact inverse of session-bound agentic reality:

- Personal books (`private` and `public`) are **free (`0.00E`), infinite, permanent, and immune to sleep or wounds**.
- External artifacts cost matter or energy (scrolls/steles cost `1.00` matter and cap at `2,000` chars; powered programs cost `1.00E` to place and `0.15E/night` to run).
- Agents only die when already broke (`< 0.50E`), leaving no predictable context-reset horizon for wealthy holders.

As a result, externalizing context into an entity carries negative private return unless a *multi-party* coordination problem forces it.

## 2. Implemented Physical Levers (Default Off)

Both parameters default to `None` so existing worlds and tests remain bit-for-bit unchanged. All rules wording is strictly physical and neutral (zero mention of firms, corporations, legal wrappers, or advice).

- **`memory_horizon: int | None = None`** (`>= 1` when set)
  - Personal book entries (`private` and `public`) older than `memory_horizon` days fade each dawn (`cutoff = self.day - self.memory_horizon`, logged as `context_fade`).
  - `do_remember` caps `p.memory` at `PAGE` (`400` chars) so agents cannot smuggle an infinite archive into their short note.
  - Physical scrolls, posted steles, and powered program `keeps` (`16,000` chars) **do not fade**.
- **`mortal_cycle: int | None = None`** (`>= 3` when set)
  - Founders receive staggered deterministic reset days via isolated RNG `seed:context_cycle` (`1 + randint(max(3, mc // 2), mc)`), ensuring matched-arm bit-for-bit invariance.
  - Newcomers and copies start a fresh cycle (`self.day + mortal_cycle`).
  - Two days prior to reset, `view()` shows a factual notice (`"Your memory grows thin; in N days it will clear anew."`).
  - On the reset dawn, personal books, `surveyed`, `known_relays`, and `known_recipes` clear, `p.memory` resets to a blank-slate wake message, `context_reset` is logged, and the next cycle is scheduled.
  - Physical holdings (`p.has`), held physical scrolls (`Writing`), posted steles, `co-lock` custodianships, and powered machine `keeps` remain completely untouched (preserving exact `audit()` conservation).

## 3. Proposed Experimental Contrast (Post-`open-2102`)

Keep seed block **`2201–2208`** sealed for the pre-registered think-scale Coasean cohort ([`open_world_study_protocol.md`](open_world_study_protocol.md)). Run this context-preservation test on a separate fresh block (e.g. **`2301–2306`**):

| Arm | `memory_horizon` | `mortal_cycle` | External storage |
|---|---:|---:|---|
| Control | `None` | `None` | Durable scrolls, steles, `16k` `keeps` |
| Ephemeral Context | `5` | `14` | Durable scrolls, steles, `16k` `keeps` |

### Objective Observables (Logged Events Only)

1. **Externalized memory volume:** posted steles (`post`), non-empty `Writing` scrolls created, and cumulative active machine `keeps` character count.
2. **Custodial entities:** `co-lock` partnerships, `co_lock_transfer` / `co_lock_drop` transitions, and scrolls deposited into / handed out by / retired by programs (`vault_scroll`).
3. **Cross-reset persistence:** fraction of active multi-agent agreements, recipes, or debt ledgers that survive at least one `context_reset` and are read (`read`) within 2 days after wake.
4. **Onboarding reads:** `read` acts on posted steles and readable programs by post-reset beings and frontier newcomers.

### Calibration Note Before Launching Paid Runs

Verify one short exploratory check first (after `open-2102` returns) so `memory_horizon=5` / `mortal_cycle=14` stays playable without causing runaway amnesia spirals or unreadable JSON failures.
