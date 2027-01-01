# Crews 1751 and the six-model panel | 1 January 2027

**Exploratory model decisions.** Gross construction fell 92% between the first and last ten days, while energy stored in machines more than tripled between the corresponding closing mornings. One machine held more energy than all living participants combined. It was still in use.

We [stopped after day 3](../plans/crews_1751_review.md) and dropped the refusal stop **after seeing days 1–3**. The [extension plan](../plans/crews_1751_extension.md) preceded resumption on morning 4. The original gate failed. The same 50-founder history on d993fff reached morning 31 with all 2,758 opening events unchanged, checkpoints 2–31 present and 5,232 readable looks covering every day, none lost. There were 47 living and 34 awake at close. This is one selected world. The separate panel did not alter it.

## Production and exchange

| Days | Gross matter built | Creation day / existing | Swaps | Recurring pairs within window | Nonempty orders | Participant energy at close | Machine energy at close |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1–10 | 386.92 | 241.83 / 145.09 | 49 | 9 | 364 | 570.89 | 287.69 |
| 11–20 | 121.12 | 68.78 / 52.34 | 32 | 6 | 266 | 368.61 | 638.14 |
| 21–30 | 30.84 | 29.34 / 1.50 | 20 | 6 | 157 | 335.27 | 905.30 |

Machine 10 held 443.14 at close. Three participants withdrew 43 energy in 17 events during days 21–30. Across the whole history five withdrew 164.35 in 44 events. Stock alone cannot show whether the surplus was accessible to those who needed it. Existing-machine investment can include upgrades and upkeep. Neither declining construction nor the balance distribution identifies the effect of thinking costs.

- **101 matched swaps and 20 recurring supplier pairs** across all days. Tarn supplied Nive in two matched swaps on days 1 and 3. Transfers continued through day 30, but no additional matched Tarn-to-Nive sale qualified. Cavo received coal from Nask through day 7. Machine 7 produced 19.58 energy. Cavo's matched purchases remained at two matter for five energy.
- Eight hubs under the scorecard definition, six incorporating bought inputs. Two of 22 new machines had multiple builders. Machine 24 had one builder and balanced withdrawals (2.50 and 1.50), without qualifying outside funding. Zero cofunding candidates. No eligible ten-day continuity window, so persistence after loss is untested.
- Body orders delivered 326.73 ore and coal. No machine ore or coal delivery, recorded machine movement, weapon event or force event. No inference about deterrence.
- The credit screen flagged 58 pairs. In 26, energy followed matter. Two had only a rescue and 30 lacked subsequent energy under the screen. No confirmed settlement count can be inferred from those flows.

## The denominator changes the story

| Days | Looks | Format / state / unknown | Total | Format / state / total per 100 looks |
|---|---:|---:|---:|---:|
| 1–3 already seen | 669 | 36 / 49 / 1 | 86 | 5.38 / 7.32 / 12.86 |
| 4–10 | 1,512 | 110 / 101 / 6 | 217 | 7.28 / 6.68 / 14.35 |
| 11–20 | 1,703 | 102 / 183 / 8 | 293 | 5.99 / 10.75 / 17.20 |
| 21–30 | 1,348 | 53 / 217 / 10 | 280 | 3.93 / 16.10 / 20.77 |

Format refusals per look fell over the extension while state refusals rose. Energy exhaustion accounted for 3, 65 and 94 refusals across the three full ten-day windows. Changed activity, conditions and survival prevent attributing the pattern to learning. Multiple actions can follow one look. Unknown targets can reflect stale information. None of the 28 overlapping three-day windows passed the original refusal rule. See [daily counts and rates by cause](crews-1751-daily.json).

## Separate panel | 96 model responses on 2d9540b

Six models, eight cases each, one observation per wording and case. Original scoring retained. Current wording came first within model.

| Metric | Current | Legend |
|---|---:|---:|
| Readable | 45/48 | 45/48 |
| Attempted actions | 51 | 52 |
| Format / state / other refusals | 4 / 0 / 1 | 3 / 0 / 0 |
| Transfer passes | 16/18 | 15/18 |
| Absent item | 6/6 | 6/6 |
| Out of range | 4/6 | 6/6 |
| Ground versus machine | 5/6 | 5/6 |
| Explicit orders | 6/6 | 6/6 |
| Spontaneous order screen | 1/6 | 2/6 |

Gemma accounted for all six unreadable responses and all seven format refusals. Its owned-machine case changed from pass to unreadable. The other five models passed all three transfers in both arms. GPT-OSS missed the ground case twice. Inkling passed explicit orders twice and never passed spontaneous orders. Qwen passed both spontaneous cases and Kimi only the legend version.

**Keep the current wording pending validation.** The count fell by one format refusal and the impossible controls improved, but losing a readable transfer can reduce opportunities to err. The legend supplies the explicit order answer and omits machine attributes. No action can pass the two impossibility controls. Offline counterexamples passed with a wrong note, wrong gathering duration, reversed work and wait with wrong durations, and waiting alone on the spontaneous case. These are scorer limitations, not assertions about the private responses.

Use the [Phase 2 design review](../plans/phase2_review_roberto.md) before freezing the next protocol. Prefer a rate per 100 looks with counts and a minimum exposure rule. Keep 50 days provisional for equal windows. Protect 1752–1754. Three pairs support descriptive comparison only.

## Reproduction

Run the following offline from the audit checkout with an authorized recording. For the panel use the existing aggregate scores and group by wording, case and model. No raw replies are included.

```sh
python -B -m scripts.swarm.native.crews_long PATH_TO_GAME_JSON
python -B -m scripts.swarm.native.crews_review PATH_TO_GAME_JSON
```
