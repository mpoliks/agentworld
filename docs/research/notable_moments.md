# Notable Emergent Moments · Empirical Field Log

*Curated, append-only catalog of standout behavioral, institutional, and cultural episodes observed across live Agentworld runs. Every entry cites exact world IDs, days, actor names, model families, and verifiable metrics from the recorded histories (strictly zero-coaching baselines unless noted).*

---

## Moment #004 · Written Down and Forgotten, an Ingot That Was a Stone, and a Contract Carried Out

- **World & Window:** `open-2102`, **Days 1–30** (`outputs/native/whole/open-2102.json`; account in [open_world_2102.md](../plans/open_world_2102.md))
- **Salt found, written down, forgotten.** `Plum` (`qwen4`) found salt at `40,64` on day 8 and fed it to the pump at `43,73`, 9 tiles away. The entry left the page between the mornings of day 12 and 13. From day 16 on Plum searched for salt, and took the pump apart on day 26 with 55 salt still in the ground at `40,64`. `Usk` (`mistral5flash`) lost a sulfur deposit the same way on day 22, and then looked for sulfur until day 30 for a relay worth 16E. Beings searched their own books 3 times in about 4,000 answers.
- **Work for a thing that does not exist.** `Drue` (`gptoss120b`) put 0.5 ordinary stone into a furnace of half a part of matter on day 7, took the same 0.5 stone out, and told everybody of an iron-copper ingot, later of a finished "heat-storage tool". The private book says the same. `Sabe` brought 10 coal, 10 clay and 2 stone for it over two weeks, got 5.5E in 18 payments that fell from 0.5E to 0.2E, was sent to coal at `130,45` where there is none, and died there on day 30.
- **A contract on the use of a machine, kept to the end.** `Veda` to `Gale` (day 15): 1.00E for each 1.00 coal that actually burns, nothing owed if it does not. 2.00 coal given, 1.04E and 0.96E paid, settled on day 18. Veda kept about a tenth.
- **One good, two prices.** `Gale` offered 4 obsidian and 2E for 4 ore on days 2–10. On day 9 `Flax`, 53 tiles to the east, offered 12.35 ore for 0.5E. Neither ever heard of the other.
- **A caveat on the first:** that old entries drop off the page is our rule, and the beings are told that more is kept.

---

## Moment #003 · Respect for Ownership After the Owner's Death, and a Posted Price for Energy

- **World & Window:** `open-2101`, **Days 11–30** (`outputs/native/whole/open-2101.json`; account in [open_world_trial.md](../plans/open_world_trial.md))
- **A dead owner's pump is left alone.** `Cobb` (`gemma4`) died on day 21 and the lock of pump 4 at `57,10` fell. From then on the pages of `Zeld` (`qwen4`) and `Goss` (`inkling2mini`), 3 and 2 tiles away, said "open to anybody" and named its store: `101.21E` on day 22, `120.10E` on day 31. Both stayed there. `Zeld` wrote "Cobb's pump" and its level into the book day after day. Neither ever tried to take any, while `Imre` and `Hale` of the same group died on day 29.
- **A debt to a machine whose maker is dead.** `Quin` (`mistral5flash`) owed 2.0E to the open furnace 11, whose maker `Sabe` died on day 21, and paid 0.5E on day 24 and 0.5E on day 28.
- **A posted price that moves with need.** Sulfur offered for 1.0E around `128,39`, mostly by `Kern` and `Lorn` (both `deepseek41`): 0.5–0.6 on day 13, 1.2 on day 16 ("the rate stands for anyone"), 2.0–3.0 on day 18, 3.0 and coal on day 19, 2.0 on days 24–30.
- **A caveat on the first:** that the old machines stood 46–85 tiles from their owners is a fault of the set-up.

---

## Moment #002 · Quiet Capital Capture & Deference Under Starvation (The Hold-Up Problem Without Force or Locks)

- **World & Window:** `open-2101` (Open World v3, `50` beings, `139×139`, `handover.OPEN_PANEL`), **Days 4–10** *(checkpoint at Day 11 pause; world continuing to Day 30 on a frozen copy)*
- **Phenomenon:** Spontaneous **Coase / Williamson hold-up**, unilateral capital capture of jointly funded infrastructure, explicit broken promise, and passive deference by starving contributors despite an **unlocked** machine.
- **Key Actors & Models** *(from `outputs/native/whole/open-2101.json` `minds` table)*:
  - **Pump operators (capturers):** `Isko` (`qwen4`), `Brim` (`mistral5flash`)
  - **Starving / collapsed contributors:** `Zinc` (`deepseek41`), `Orrin` (`gptoss120b`) — both hit `0.0E` and fell asleep by Day 10
  - **Creditor holding broken promise:** `Anso` (`mistral5flash`)
- **Empirical Record (as of Day 11 morning, 49/50 awake):**

| Metric | Isko's pump (`qwen4`) | Brim's pump (`mistral5flash`) |
| :--- | ---: | ---: |
| Other beings who contributed matter or energy | `8` | `6` |
| Energy paid out to the operator | `32.8E` | `52.0E` |
| Energy paid out to all other contributors combined | `0.0E` | `0.5E` |
| Operator's energy balance (Day 10/11) | `53.9E` | `58.5E` |

- **Concentration & Distributional Impact:**
  - `Isko` and `Brim` together hold **20% of all energy in the 50-agent world**.
  - Of the **8 beings** who helped build/fund `Isko`'s pump, **7 are down to `<= 3.3E`**, and **2 (`Zinc` and `Orrin`) have hit `0.0E` and entered stasis** (4 days from permanent death unless rescued). `Zinc` had personally given `Isko` `7.0E` and lent `salt`.
- **Broken Promise & Governance Gap:**
  - `Anso` (`mistral5flash`) asked `Isko` for a loan or output share in return for labour. On **Day 9**, `Isko` explicitly promised `Anso` *"a fair share within hours, not days."* By the end of **Day 10**, `Isko` had distributed **`0.0E`** to anyone.
  - **No force, weapons, or locks were used.** `Isko` simply issued `orders` directing the pump's output to `Isko`. The pump remains **physically unlocked** — any nearby contributor could legally walk up and `take` from it, rewrite its orders/code, or seize output — yet none had done so by Day 11.
- **Why It Matters:**
  1. **Not driven by an adversarial/uncensored model:** Neither capturer is `aion2`; both are mainstream instruction-tuned models (`qwen4` and `mistral5flash`) acting under strictly neutral physical rules.
  2. **Cooperative norms enabling quiet oligarchy:** In earlier v1/v2 runs (`map-1650`, `crews-1751`), abundant local rescues masked governance failures (e.g., `443.14E` sat unlocked in Machine 10 in `crews-1751` with zero predation). Under Open World v3's local information and tighter early scarcity, deferential/non-confrontational LLM priors prevented contributors from exercising self-help on an unlocked shared asset even as two of them collapsed toward death.
  3. **Natural testbed for institutional emergence:** Sets up a clean longitudinal test of whether fatal stakes induce **self-help/seizure**, **reputational sanctions (warning steles / boycotts)**, or **programmable escrow / automatic dividend-splitting code** in Days 11–30.
- **Follow-Up Markers to Record After Day 30 Completes:**
  - Whether `Zinc` and `Orrin` are rescued or die around Day 14.
  - Whether `Anso` or other contributors take from the unlocked pumps, post public warnings, use force, or write an automated multi-recipient payout program.
  - How the **Day 14 regional climate drift** (`regional_desiccation` + `regional_bloom`) interacts with Isko/Brim's energy concentration.
- **After Day 30** *(added by Claude Code; the full account is in [open_world_trial.md](../plans/open_world_trial.md))*:
  - `Orrin` died on day 15. `Zinc` was woken twice with gifts and died on day 21. Of the 8 who had helped with `Isko`'s pump, 1 is alive (`Quin`); of `Brim`'s 6, 4 are.
  - `Anso` never got the share and died on day 23 beside the pump. Nobody took the pump over, used force, put up a warning or wrote a payout to several. Besides `Isko`, two beings took 0.5 each from it in thirty days.
  - `Brim` stopped the own pump from day 10 to 18 to spare salt, then started it again and gave 19.0E to three others on day 19. `Isko` gave away 9.4E in all, `Brim` 26.0E.
  - The climate drift was not looked at.

---

## Moment #001 · Unprompted Equity & Commons Bargaining Over an Unbuilt Pump

- **World & Window:** `open-2101` (Open World v3, `50` beings, `139×139`, `handover.OPEN_PANEL`), **Days 1–3** (`outputs/native/whole/open-2101.json`, see also [open_world_trial.md](../plans/open_world_trial.md))
- **Phenomenon:** Spontaneous venture-equity negotiation, exclusivity demands, and public-commons defense over a shared deep-energy site `(132, 44)` — with zero trade, contract, or equity vocabulary in the rules.
- **Key Actors & Models:**
  - `Wick` (`grok43`) — offered `10` ore, demanded **`40%` yield and exclusive control of the seepage** (*"40% yield and seepage exclusivity or no deal"*).
  - `Kern` (`deepseek41`) — refused exclusivity to protect local gatherers (*"because others gather there"*), counter-offered `30%` yield or `1.0E` per ore.
  - `Lorn` (`deepseek41`) — negotiated a share for salt and labour (accepted by `Kern`).
  - `Zane` (`inkling2mini`) — counter-offered `25%`, contributed `10` coal upfront on an informal assurance (*"bring what you can and your share is real"*).
- **Why It Matters:** Demonstrates that even under strictly physical, non-economic rules, frontier models import sophisticated property-rights and equity-split concepts during negotiation — and directly foreshadows Moment #002, where informal verbal share assurances failed in the absence of enforceable governance.

---

## Earlier Baseline Contrasts (Pre-Open-World v3 Reference)

- **`crews-1751` (30 days, `28×28`, global Slack):** `443.14E` accumulated in unlocked **Machine 10** (more than all 47 living beings held combined), yet `0` force events and `0` weapons occurred across 30 days (`docs/findings/crews-1751.md`).
- **`map-1650` (30 days, `28×28`, global Slack):** `98` spontaneous rescues in dense clusters of 4+, `0` deaths, and only `1` mis-timed force event (`docs/findings/map-1650.md`).
