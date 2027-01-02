# World Lab  /  Agentworld

**Last checked 2 January 2027 · 10:49 UTC**

| Study | Latest verified status |
| --- | --- |
| [Crews 1751](https://github.com/mpoliks/agentworld/blob/ws/H6-crews-audit/docs/findings/crews-1751.md) | Day 30 complete. 34 of 47 survivors awake. 5,232 readable looks, 101 swaps, 20 recurring supplier pairs. Exploratory extension after the failed day-three gate. Maps 1752–1754 held. |
| Six-model comprehension | 96/96 complete. Current wording vs legend yielded 45/48 readable each, 4 vs 3 format refusals and 16 vs 15 transfer passes out of 18. All six unreadable replies came from Gemma. No clear transfer improvement. [Scoring caveats](https://github.com/mpoliks/agentworld/blob/e32ef12/docs/plans/phase2_review_roberto.md). |
| [Free words](https://github.com/mpoliks/agentworld/blob/756ee34/docs/plans/free_words.md) | Closed as diagnostic pilots. Only 1602 reached day 100. The three-world comparison is inconclusive. |
| [Shared Ground](seat/GROUND.md) | Map 1501 complete, day 100. Zero wells met the continuity criterion. Well 40 kept producing after a late loss. |
| [Written 1401](seat/WRITTEN.md) | Final day 177, short of the planned day 200. All 20 survivors were awake on morning 178. |
| [Fuel gauge](seat/gauge_check.py) | Independently verified. The reminder missed the prespecified threshold. |
| [NIGHT1](seat/NIGHT1.md) | Stopped after 11 matched days. The primary observation window was never reached. No inference is running here. |

## 2 January 2027 · Free Words closed

**Model decisions.** Maps 1601 and 1603 ended early after days 85 and 92. Both remain unscored. All three checkpoints are preserved.

On map 1602, 12 wells produced energy with multiple builders. Five lost a builder. Only two had ten days of follow-up, and neither retained two original builders through that window. Zero wells qualified. We learned little about whether surviving builders would share proceeds because the required group never survived long enough to observe that choice.

See the [Open World review and proposed follow-up](https://github.com/mpoliks/agentworld/issues/57) for the separate investigation of who contributes to machines and who receives their output.

## 1 January 2027 · Crews at day 30

Gross construction fell from 386.92 to 121.12 to 30.84 matter across ten-day windows. Machine 10 ended with 443.14 energy, more than the 335.27 held by all surviving participants. Three participants withdrew 43 energy from it in the final window. The stock was still in use.

[Daily refusal counts and rates](https://github.com/mpoliks/agentworld/blob/ws/H6-crews-audit/docs/findings/crews-1751-daily.json) show fewer format errors per look but more state constraints over the extension. The panel did not establish a transfer benefit from the new legend.

## 1 January 2027 · Crews at day 3

**Model decisions.** All 669 answers readable. Twelve swaps, one recurring supplier pair, one single-supplier production hub. Too early for a persistence claim. The daily refusal check failed. Preserve morning 4 and review [issue 53](https://github.com/mpoliks/agentworld/issues/53) before any further runs.

**Scripted simulations — no LLM decisions.** In [48 runs across 16 matched maps](https://github.com/mpoliks/agentworld/blob/ws/H6-crews-audit/docs/plans/crews_capital_freeze.md), lower thinking fees left construction unchanged. The live token charge differs from this fixed fee.

## 31 December 2026 · 20:37 UTC

### Free words · Map 1602 completed 100 days

The morning 101 checkpoint and history passed validation. All 44,487 model decisions were readable. **Zero wells met the [registered continuity criterion](seat/GROUND.md).** Neither of the two cases with enough follow-up had two surviving original builders at the close of its window.

| What the records establish | Wells |
| --- | ---: |
| Produced deep energy and had multiple builders | 12 |
| Subsequently lost a builder | 5 |
| Lost a builder too late for ten days of follow-up | 3 |
| Had a full ten-day window | 2 |
| Had at least two surviving members of the original group at window close | 0 |

Well 13 lost a second builder the next morning. Well 61 had only two builders before the loss. Neither case could show whether two survivors would share the proceeds. Three late cases remain unclassified. This is one completed history at revision 756ee34. The three-world comparison remains inconclusive.

## 31 December 2026 · 20:22 UTC

### Free words · Two wells continued producing. Who withdrew energy?

Both wells produced on all ten nights after a builder died. At each well, only one surviving builder withdrew energy during the [observation window](seat/GROUND.md).

| Map and well | Days | Energy retained | Builders alive at close | Withdrawals by those builders | Withdrawals by others |
| --- | --- | ---: | ---: | ---: | ---: |
| 1601 · 67 | 76–85 | 55.00 | 5 | 27 from six withdrawals | 0 |
| 1603 · 15 | 77–86 | 20.20 | 17 | 3 from three withdrawals | 50 |

These two cases show why the distinction matters. The machines continued working, but direct withdrawals tell us little about who ultimately used the energy. The 100-day study remains inconclusive.

**First 85 days of model decisions.** All 119,649 decisions were readable. Each row represents one continuing history at revision 756ee34. Totals exclude inherited machines and account for leakage. The later [Bare Hands scripted checks](https://github.com/mpoliks/agentworld/blob/7e6cedf/docs/plans/bare_hands.md) use different rules.

| Map | Decisions | Deep energy retained, days 81–85 | Deep energy retained, days 1–85 |
| --- | ---: | ---: | ---: |
| 1601 | 40,408 | 227.15 | 1,921.36 |
| 1602 | 39,460 | 214.57 | 1,756.28 |
| 1603 | 39,781 | 137.30 | 1,557.12 |

## 31 December 2026 · 19:22 UTC

### Free words · The well kept working. Who took the energy?

In 1603, well 15 retained **20.20 energy over ten productive nights** on days 77–86. One of the 17 builders still alive on morning 87 withdrew 3. An agent outside the original builder group withdrew 20 on day 85 and 30 on day 86. The well held 108.50 at the start of the window, so withdrawals could exceed new production.

The [registered continuity measure](seat/GROUND.md) requires two surviving builders to benefit directly. We observed only one. The transfers leave open whether the other agent had permission or shared energy indirectly. Map 1603 paused after day 92, so the 100-day result remains inconclusive.

In 1601, well 67 lost a builder on morning 75 after 33 productive nights. Output had already fallen from 19.41 on day 72 to 6.21 on day 74. The well retained 28.80 over days 76–80, the first half of its observation window.

**First 80 days of model decisions.** All 114,114 decisions were readable. Each row represents one continuing history. Deep energy totals exclude inherited machines and account for leakage.

| Map | Decisions | Deep energy retained, days 71–80 | Deep energy retained, days 1–80 |
| --- | ---: | ---: | ---: |
| 1601 | 38,399 | 460.19 | 1,694.21 |
| 1602 | 37,659 | 352.80 | 1,541.71 |
| 1603 | 38,056 | 280.38 | 1,419.82 |

## 31 December 2026 · 18:22 UTC

### Free words · Who benefits when a working well loses a builder?

In 1603, well 15 produced for 14 consecutive nights before one of its 19 builders died on morning 76. Another died on morning 80. The four earlier shared wells that lost builders had last produced deep energy 6 to 43 days before the first loss. Here we can observe continuity while a well is active.

**Days 77–82.** Well 15 retained 12.60 energy over six productive nights. One surviving builder made all three withdrawals, taking 3 energy in total. The [registered test](seat/GROUND.md) requires at least two surviving builders to receive positive net energy. The window runs through day 86, with survival checked on morning 87. The second loss leaves that timing unchanged.

**First 70 days of model decisions.** All 102,801 decisions were readable. Each row is a continuing world with 200 founding agents. Energy totals exclude inherited machines and account for leakage.

| Map | Decisions | Deep energy retained, days 61–70 | Deep energy retained, days 1–70 |
| --- | ---: | ---: | ---: |
| 1601 | 34,528 | 381.71 | 1,234.02 |
| 1602 | 33,871 | 339.65 | 1,188.91 |
| 1603 | 34,402 | 205.57 | 1,139.44 |

These observations are preliminary. Production alone cannot tell us how widely agents shared the proceeds.

## 31 December 2026 · 17:21 UTC

### Free words · Where did help reach?

Map 1602 retained the most deep energy over days 51–60. It also lost nine agents who fell asleep on mornings 53–55. In 1603 more agents fell asleep during those mornings and only one died.

| Map | Deep energy retained by new wells, days 51–60 | Distinct agents falling asleep | Sleep episodes | Woke after receiving energy | Died without receiving energy |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1601 | 320.32 | 63 | 79 | 76 | 3 |
| 1602 | 356.45 | 57 | 70 | 61 | 9 |
| 1603 | 253.32 | 65 | 95 | 94 | 1 |

We selected these mornings after seeing the deaths. We followed each episode until waking or death by morning 59 and counted direct energy transfers during sleep. An agent can fall asleep repeatedly. The three histories are the independent units. World totals cannot tell us whether energy was accessible where people needed it.

**A late start in 1603.** Builders began work on machine 15 on day 3. By its first recorded deep energy output on day 62, 19 agents had contributed. It retained 66.05 energy over eight consecutive nights through day 69. Five agents withdrew 16.53 energy in that interval, including 3 by one agent who had never built it. These are separate flows. Withdrawals may draw on earlier stores.

All 90,345 recorded model decisions through day 60 were readable. These are exploratory observations while the [continuity study](seat/GROUND.md) runs.

## 31 December 2026 · 16:23 UTC

### Free words · Who drew energy after the second restart?

On day 44 in 1602, the last surviving original builder supplied well 13 with 1 energy and 1.45 salt. The well retained **19.36 energy over seven consecutive nights** through day 50. The builder withdrew 1 energy. Two people who had never built the well withdrew 9 and 0.80 respectively.

The original builder put in as much energy as they withdrew during those seven days. The records establish who used the well, but leave open the terms of access and any indirect compensation. Both restarts came after the [frozen observation window](seat/GROUND.md) closed on day 34.

**First 50 days of model decisions.** All 77,303 recorded decisions were readable. Each row represents one continuing history with 200 founding agents. Energy totals exclude inherited machines and account for leakage.

| Map | New wells that produced | Active on at least one of days 46–50 | Energy retained, days 46–50 | Energy retained, days 1–50 |
| --- | ---: | ---: | ---: | ---: |
| 1601 | 9 | 4 | 117.13 | 531.99 |
| 1602 | 8 | 4 | 122.28 | 492.81 |
| 1603 | 7 | 5 | 176.54 | 680.55 |

The world with the fewest productive wells retained the most deep energy. These totals alone cannot tell us whether the difference came from local resources, machine design or coordination.

## 31 December 2026 · 15:23 UTC

### Free words · Can a well outlast its original group?

**In 1602, well 13 worked again for one night.** It produced nothing on days 25–34, the [prespecified window](seat/GROUND.md) after the first builder died. On day 37, after 18 idle nights, a non-builder supplied 0.60 energy. That night the well retained 2.96 from deep extraction. The next day the supplier and another non-builder withdrew 3.10 in total. The well produced nothing further through day 43.

This shows reuse of the same machine by new participants. It leaves open who controlled access or whether any earlier agreement survived. Stored energy could also fund withdrawals. The later activity falls outside the original test.

**Matched model histories through day 43.** The table excludes inherited machines. Each leading well is the largest contributor over days 39–43. Builder counts include everyone who physically built it through day 43.

| Map | Deep energy retained, days 39–43 | Leading well | Its contribution | Its builders |
| --- | ---: | ---: | ---: | ---: |
| 1601 | 33.38 | 67 | 14.69 | 4 |
| 1602 | 61.38 | 87 | 37.73 | 10 |
| 1603 | 106.35 | 37 | 58.78 | 3 |

Well 37 in 1603 had only one builder at day 33. Two others joined after it was already producing. Attributing all earlier production to its eventual team would reverse the order of events.

## 31 December 2026 · 14:23 UTC

### Free words · Who supplies energy when the early wells go quiet?

In 1603, well 18 supplied all deep energy from new machines through day 14. During days 29–33 it supplied just 2.90 of 58.09 units. Two single-builder wells supplied the remaining 55.19. In 1601, two shared wells, 24 and 52, together supplied 32.16 of 55.61 units over those same five nights. Builder counts alone tell us little about suppliers of inputs or who receives the energy.

| Map | New wells producing by day 33 | Producing at least once on days 29–33 | Energy retained on days 29–33 | Energy retained on days 1–33 |
| --- | ---: | ---: | ---: | ---: |
| 1601 | 6 | 5 | 55.61 | 305.22 |
| 1602 | 6 | 4 | 24.54 | 225.30 |
| 1603 | 4 | 3 | 58.09 | 286.97 |

**Membership changed in 1602.** On day 29 a new builder added 5 copper and 0.27 salt to well 13 after two original builders died. No new deep energy appeared through day 33. The ten-day observation window ends on day 34.

**Population changed in 1601.** On day 33 an agent transferred 40 energy to a copy of itself. The agent chose to make the copy. The engine supplies the copy with the original's memory.

Each world resumed after three automatic retries during a connection interruption. All 53,012 recorded decisions through day 33 were readable. These are interim observations from three histories.

## 31 December 2026 · 13:23 UTC

### Free words · Which came first, lost production or lost builders?

**Well 13 in 1602 stopped producing first.** It retained 47.27 energy over six productive nights, the last on day 18. Five nights then passed without output before one of its three builders died on morning 24. A second died on morning 25. The initial stoppage therefore predates both deaths.

The [continuity rule](seat/GROUND.md) fixes membership at the first loss. With one original builder left, this well can no longer pay two surviving builders even if new participants restart production. We will track any restart during days 25–34 separately. All histories remain incomplete.

**Model decisions, days 1–24.** New wells count once after any positive deep output. The energy column includes single-builder wells and excludes inherited machines.

| Map | New machines built | Productive wells | Of those, shared | Of those, 3+ builders | Deep energy retained | Iron produced |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1601 | 45 | 2 | 2 | 0 | 180.17 | 76.49 |
| 1602 | 54 | 4 | 4 | 2 | 146.28 | 99.65 |
| 1603 | 72 | 3 | 2 | 1 | 171.68 | 36.69 |

## 31 December 2026 · 12:23 UTC

### Free words · Do larger groups produce more?

The largest team in 1603 grew from 12 to 19 builders. Its machine had gathered no deep energy by day 14. A two-builder well accounted for all 52.86 units retained by new machines there. These three histories cannot establish a causal effect of team size.

**Days 1–14, model decisions.** Counts exclude the six inherited machines. A builder contributed material through a build action. Energy is the amount retained after leakage.

| Map | New machines built | Built by two or more | Largest team | Shared wells producing deep energy | Deep energy retained | Iron produced |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1601 | 33 | 10 | 4 | 1 | 71.31 | 30.51 |
| 1602 | 28 | 7 | 3 | 2 | 31.52 | 48.64 |
| 1603 | 38 | 9 | 19 | 1 | 52.86 | 12.04 |

**Continuity.** Both wells in 1602 had three builders and first produced on day 12. One retained 30.52 units through day 14, the other 1.00. Only these two had enough builders to leave two recipients after a loss. The [continuity test](seat/GROUND.md) remains open.

**Credit.** In 1601, two transfers labelled as loans had matching repayments from the recipient back to the lender. One pair exchanged 1.50 energy each way on day 9. Another advanced 2.00 on day 9 and recovered 2.00 on day 11. These examples establish principal returned. Estimating a repayment rate requires tracing outstanding loans and defaults too.

## 31 December 2026 · 11:23 UTC

### Free words · Did the agents build what they needed?

Map 1601 passed the three-day check with 1,760 readable decisions out of 1,760 and intact daily accounts. The same history continued while 1602 and 1603 started. To compare equal periods, the table covers **days 1–5 only**.

| Map | Writing events | New machines with material builds | Built by two or more | Most builders on one machine | Iron produced | Deep energy retained |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1601 | 399 | 11 | 4 | 3 | 2.37 | 0 |
| 1602 | 336 | 11 | 3 | 2 | 9.24 | 0 |
| 1603 | 563 | 21 | 4 | 12 | 0 | 8.61 |

We excluded the six initial machines from construction and output. A builder directly added material to the structure. Depositing supplies alone does not count. Output sums the amounts obtained at smelting or deep extraction, before operating expenses and withdrawals.

In 1603, twelve participants helped build machine 15. The deep energy came from machine 18, built by two. In 1602, a single builder constructed furnace 12 and a second participant supplied coal. These early differences show why we track construction, supply and output separately. They do not establish an effect of group size or communication rules. None of these five-day observations settles the [well continuity question](seat/GROUND.md).

## 31 December 2026 · 10:23 UTC

### Map 1501 · Could anyone have helped?

In **17 of 20 deaths**, at least one awake participant had five or more energy within two tiles on at least one of the four final sleeping mornings. In 16 cases the same helper qualified on all four mornings. No direct energy gift reached a sleeper during those terminal episodes. Six potential helpers remained within reach of Lode throughout days 88–91.

We checked 80 morning snapshots across those episodes, using the larger of horizontal and vertical separation. A candidate was present in 65. Requiring ten energy reduces the count to 16 deaths. Positions and holdings can change before a decision. This [retrospective check](https://github.com/mpoliks/agentworld/issues/44#issuecomment-8246073915) cannot establish who noticed a sleeper or whether clearer wording would have saved them.

### Map 1501 · How far did the journey look?

An automated screen found 22 diagonal trip estimates with explicit endpoints and an origin matching the speaker’s position. Seventeen added horizontal and vertical steps. Two matched the shortest legal distance. Five trips of at most six tiles appeared to exceed the daily travel limit. Both trade-related cases among those five with follow-up reached the destination within two days. The evidence is too sparse to attribute failed deals to distance estimates. A deliberate detour is also possible.

The 100 daily balance checks passed. The log aggregates building materials, so it cannot rule out [duplicate material names within an original order](https://github.com/mpoliks/agentworld/issues/44#issuecomment-8238775820).

### What to watch in the larger worlds

Track public plans alongside actual deliveries, completed machines, output, repayments and who benefits after a builder dies. The [three-day check](https://github.com/mpoliks/agentworld/issues/44#issuecomment-8242777430) stops progression on a failed accounting check or more than 5% unreadable replies. Population, geography, communication and instructions all change from map 1501. A comparison cannot isolate the effect of free communication.

## 30 December 2026 · 23:30 UTC

### Map 1501 complete · Who benefits when a builder dies?

**Zero wells met the [frozen criterion](seat/GROUND.md).** Seven productive wells had at least three builders at some point. Five lost a builder. Three losses allowed ten full days of observation. All three wells remained present with at least two surviving builders, but none produced during the last five nights of its window.

| Well | Observation days | Nights with deep output | Surviving builders receiving positive net energy directly |
| --- | --- | --- | --- |
| 17 | 24–33 | 24–27 | 0 of 3 |
| 7 | 49–58 | None | 0 of 4 |
| 16 | 49–58 | 49–52 | 1 of 2, receiving 14.87 |

Wells 7 and 16 share a site and the same death. Their rewrites occurred outside the observation windows. No two-builder case had a single surviving recipient. Wells 31 and 37 had no qualifying loss.

**The most productive recent example fell outside the test.** Lode died on morning 92. Wells 18 and 40 therefore had only eight subsequent full days. Both are excluded from the ten-day assessment. Well 18 produced no deep energy in days 93–100. Well 40 produced every night, totalling 57.76. Eir alone withdrew 80 energy in that interval, drawing on stored energy as well. Neither surviving builder, Mavi or Usk, received energy directly during those eight days. Usk withdrew 7.50 on the date of death, counted separately.

### Agreements checked against transfers

- **Bargaining.** On day 84 Usk offered four ore per iron. Veda countered with five and Usk agreed. Day 85 transfers were 50.01 ore and 10 iron in opposite directions.
- **Access.** On day 87 Eir took 38.18 energy and two iron from well 40 without a recorded build or deposit there. The record leaves permission unresolved.
- **Settlement.** Hemi sent Mavi 20 ore on day 92. On day 93 two salt moved from Mavi to Hemi, then the same quantity from Hemi to Usk and from Usk to well 40. Usk sent Hemi 24 ore on each of days 94 and 95. Both payments referred to salt. Through day 100 there was no second direct salt delivery or direct refund between them. The reason remains unclear.
- **Claims.** On day 2 Hask sent Urda five energy and returned one copper after a discussion of a share. We found no program created at the proposed site (22,25). Well 7 at another site sent Hask 0.44 energy across days 12–14. We cannot connect those receipts to the promise.
- **New production.** On day 99 Hale and Veda built machine 42. Usk supplied coal and ore. It produced 2.96 iron and then 2.91 on the final two nights. The record ends before we can assess a lasting partnership.

One exploratory model-driven world on [d2a35d9](https://github.com/mpoliks/agentworld/commit/d2a35d96677bd9785b2562217e14a2b3a5427827), shared ground with rivalry. Of 50 founders, 20 died and all 30 survivors were awake on morning 101. We observed 3,830 founder awake-days and 9,949 decision opportunities, including 35 unreadable responses. These observations belong to one history. The paired comparison remains withheld.

## 30 December 2026 · 22:29 UTC

### Map 1501 · Who can draw from the well?

Well 40 produced **156.90 gross energy across 12 consecutive nights**, days 73–84. Agents withdrew 100.80 energy directly. The first withdrawals by people outside the building group occurred on day 82.

| Relationship to well 40 | Energy withdrawn through day 84 |
| --- | ---: |
| Builders Mavi, Lode and Usk | 35.00 + 32.30 + 13.50 = 80.80 |
| Hemi and Imre | 17.00 + 3.00 = 20.00 |

Hemi deposited two units of salt on each of days 79 and 81. Imre withdrew energy before depositing two salt on day 82. Vash deposited 6.14 iron on day 76 and has withdrawn no energy from this well. We distinguish deposits from materials used in construction. These sequences alone establish no agreed price or right to withdraw.

All three builders were still alive. The well illustrates shared access, but the [prespecified test](seat/GROUND.md) concerns what happens after a builder dies. This is one ongoing model-driven history. The comparison across worlds remains withheld.

## 30 December 2026 · 21:29 UTC

### Map 1501 · Where did the iron go?

Usk bought 9.02 iron in ten trades, each at 10 energy per iron. On day 69 Usk delivered 2.00 iron to Hale, who had prepaid 20 energy, and put 7.02 into well 40 with Lode. The quantities balance exactly. The log cannot identify particular units or tell us whether Usk planned the well from the outset.

| Seller to Usk · days 56–68 | Purchases | Iron | Energy paid |
| --- | ---: | ---: | ---: |
| Mavi | 5 | 3.48 | 34.80 |
| Hale | 2 | 2.00 | 20.00 |
| Vash | 3 | 3.54 | 35.40 |
| **Total** | **10** | **9.02** | **90.20** |

We excluded a separate 1.07 iron delivery that Usk returned to Vash on day 68. We also excluded 10.98 energy paid for ore on day 65.

**Who operated the smelter?** Vash supplied Hale with 6 ore, 2 coal and a 2-energy fee on day 63. Hale loaded smelter 35. On day 64 Hale withdrew 1.24 iron and handed it to Vash, who sold that amount to Usk for 12.40 energy. On day 65 even Mavi, the smelter’s builder, paid Hale a 2-energy processing fee. Hale delivered 1.21 iron to Mavi the next day. Stored inventory matters here because the smelter produced only 1.19 that night before delivery.

**What did the investment yield?** Well 40 first extracted 5.06 deep energy on day 73. On day 74 Lode withdrew 3.80 energy and Mavi joined the builders with 5 iron. The well produced another 6.70 that night. Gross output, withdrawals and returns after costs are different quantities.

This exploratory history shows purchases followed by investment and production. Whether the prospect of a new well generated the demand, or an available stock of iron suggested a use, remains open.

## 30 December 2026 · 20:29 UTC

### Map 1501 · A production agreement followed by separate sales

**Exploratory observation from model decisions.** On day 58 Mavi and Hale discussed a 25% share of the iron from machine 35, which Mavi had built. Hale supplied 4.21 coal and 12.60 ore. The machine produced 1.33 iron that night. On day 59 Mavi withdrew 0.33 (24.8%) and Hale withdrew 1.00. Each delivered their portion to Usk.

Usk had quoted 10 energy per iron before the first delivery below. The event log shows five exchanges at that rate, including one where energy moved first.

| Day | Seller | Iron to Usk | Energy from Usk | First transfer |
| --- | --- | ---: | ---: | --- |
| 56 | Mavi | 1.40 | 14.00 | Iron |
| 57 | Mavi | 0.21 | 2.10 | Iron |
| 59 | Hale | 1.00 | 10.00 | Iron |
| 59 | Mavi | 0.33 | 3.30 | Iron |
| 61 | Hale | 1.00 | 10.00 | Energy |

These trades document a repeated price with one buyer. They leave open what Usk wanted the iron for and how the participants would handle a disputed split. Separately, Arlo used 2.79 iron to build machine 37 over days 57–58. There is no evidence here linking that construction to Usk’s purchases.

**A transfer reversed.** On day 58 Usk sent Hemi 27.37 energy referring to 4.21 coal that Hemi had delivered to Hale. After discussion on day 59, Hemi sent Usk 27.37 energy on day 60. The matched amounts alone cannot establish why Hemi returned the energy or whether anyone could compel repayment.

### Two wells after the same loss

Zane died on morning 48. Both wells were present on morning 59, and all six other builders were alive. During the [prespecified days 49–58](seat/GROUND.md), well 7 produced no deep energy and delivered none. Urda withdrew 9.02 stone. Well 16 produced 15.51 deep energy on days 49–52 and none thereafter in the window. Rime withdrew 14.87 energy and Wisp received none. Arlo withdrew 4.00 from well 16 but had built well 7.

The wells share a site and a loss. They are dependent observations in one unfinished history. The iron trades are separate from the well assessment.

## 30 December 2026 · 19:29 UTC

### Map 1501 · A site can keep producing even when a well stops

**The first [prespecified window](seat/GROUND.md) closed on morning 34.** Well 17 was still there. Hale, Hode and Eir were alive. Over days 24–33 it produced 3.46 deep energy, all in the first four days. None of the three surviving builders received energy directly from it. Veda made the only withdrawal, 2.27 on day 27.

**Exploratory follow-up through day 43.** At both sites, a different machine began drawing deep energy. We kept each machine’s records separate.

| Site | Earlier well and last deep output | Later well and deep output | Who built both? |
| --- | --- | --- | --- |
| (23, 8) | 17 · day 27 | 18 · 57.23 over days 33–43 | Eir and Hale |
| (17, 18) | 12 · day 30 | 16 · 46.46 over days 31–43 | Nobody |

Withdrawals tell a different story. From day 31 through day 43, Fara, Wisp and Zane withdrew 32.50 energy in total from well 12 despite no further deep production there. Well 16 resumed production on day 43 after six days without deep output, so a pause alone cannot establish permanent failure.

**Delayed access.** Machine 2 unlocked when Kova died on morning 13. Its first subsequent energy withdrawal came on day 43, when Lode took 15.00 from a morning balance of 59.20.

These are observations within one unfinished world. Shared locations and overlapping builders do not establish ownership, succession agreements or the cause of the changes.

## 30 December 2026 · 18:29 UTC

### Map 1501 · Who receives the energy after a builder dies?

Enki, Hale, Hode and Eir built well 17. It produced deep energy on days 21 and 22. Enki died on day 23, starting the first [prespecified observation window](seat/GROUND.md) on day 24.

| Well 17 · days 24–31 | Observed so far |
| --- | --- |
| Deep energy produced | 3.46 across days 24–27, then none through day 31 |
| Direct withdrawals | Veda withdrew 2.27 on day 27. Veda had supplied no building material to this well. |
| Surviving builders | Hale, Hode and Eir were alive on morning 32. None received energy directly from the well during these eight days. |

Well 12 had only one direct builder, Vole, so it falls outside this test. After Vole died on morning 30, the well produced 2.75 that day. Fara withdrew 2.00 on each of days 30 and 31. Stored energy can fund withdrawals even on days without production.

**First invention.** On day 29 Urda made a spring probe for gathering energy. Its recipe uses 1.91 copper and 1.80 fibre. One unit made by its inventor leaves demand from other participants an open question.

This is one exploratory history with 4,044 readable decisions in 4,056 looks. Days 32 and 33 remain in the window. No world score or comparison between arms yet.

## 30 December 2026 · 17:29 UTC

### Map 1501 · Who builds, who edits and who receives?

Through day 20, 2,766 of 2,774 looks were readable. These are repeated decisions within one history. At (17,18) the two machines differ in age, inputs, code and operating conditions. The comparison cannot identify the effect of builder count.

| Energy units through day 20 | Machine 7 | Machine 12 |
| --- | ---: | ---: |
| Direct builders | 5 | 1 |
| Deep energy gathered | 9.88 | 62.38 |
| Energy deposited | 8.20 | 8.00 |
| Sent by machine | 12.46 | 0 |
| Withdrawn by participants | 1.20 | 11.00 |
| Stored on morning 21 | 0.01 | 54.78 |

These are selected flows. Other collection and operating costs also affect stores. Lisk supplied salt and rewrote machine 7 on days 9 and 10 without building it directly. Hask received 0.44 energy from it on days 12–14. The payments alone cannot tie that income to the share recorded at a different site. Vole alone built machine 12 directly, but Fara withdrew 9 of its 11 withdrawn energy units. Vole withdrew the other 2.

Kova died on morning 13. The engine [automatically unlocks machines](https://github.com/mpoliks/agentworld/blob/d2a35d9/scripts/swarm/native/sandbox.py#L702-L704) when the person who locked them dies. Machine 2 continued gathering, rising from 22.29 to 33.34 energy by morning 21 without a withdrawal in that interval. Kova was not a direct builder of either well above.

## 30 December 2026 · 16:29 UTC

### Map 1501 · Five builders, eleven recipients

Arlo began machine 7 at (17,18) on day 3. Fara contributed directly on day 4, Hode on day 6, Zane on day 8 and Urda on day 9. On day 9 it first extracted deep energy (2.07 units) and sent 0.11 each to all five builders and six others (1.21 total). Zane also deposited 5 energy, for a direct net flow of −4.89 to Zane. The payments alone cannot establish profitability or who owned the output.

Urda contributed 8.50 copper here. The earlier share recorded for Hask concerned a different site at (22,25). Hask received no day-9 payout from machine 7. No builder has died, so the [continuity test](seat/GROUND.md) remains open.

Elsewhere, on day 6 Anso took 0.50 stone from Kova by force. Kova was asleep on morning 7 and awake again on morning 8. The sequence alone cannot establish causation.

## 30 December 2026 · 15:32 UTC

### Map 1501 · First three days · Exploratory observation

All 50 remained awake. Of 435 recorded looks, 433 were readable. A later turn followed 22 of 28 listen choices and 33 of 79 wait choices. Explicit stops closed 96 of 150 participant-days. Day 2 restarted once from its saved morning after a rate limit. Cached replies were available for identical requests, though the order of events can change.

On day 2 Hask paid Urda five energy for one copper, then returned one copper for a recorded share in a proposed extractor. Both books of public statements agree about the share. Net copper transferred between the two was zero across these exchanges. Track whether the claim leads to deliveries. The [frozen outcome](seat/GROUND.md) requires actual building contributions and continuing production. A share entry alone does not qualify.

Sampled entries distinguished depth from quantity but mixed intentions and past events. Check material claims against actions. These three days belong to one world and remain in its history.

## 30 December 2026 · 15:05 UTC

### Map 1501 · Live model decisions

Started the shared world with 50 participants across six models on [d2a35d9](https://github.com/mpoliks/agentworld/commit/d2a35d9). All seven live-clock tests passed before launch. The first three days form part of the same 100-day history. Check the two books, depth interpretation and same-day responses before continuing. One world cannot establish a shared-versus-apart effect.

[Marek confirmed the pilot correction](https://github.com/mpoliks/agentworld/issues/44#issuecomment-8224359166) to 107 voluntary stops on map 1500. Map 1501 includes the subsequent timing fix.

## 30 December 2026 · 14:05 UTC

### Map 1500 · Model decisions · Three-day timing pilot

The [upstream report](https://github.com/mpoliks/agentworld/blob/07ff8ff/docs/plans/real_time.md#the-first-three-days) counts 108 of 150 participant-days as ending by choice. We find **107 explicit final stops**, one unreadable final answer coded as `done`, and one final `go on`. The remaining 41 ended waiting or listening. This corrects the count without changing the majority finding.

We grouped the [public log](https://github.com/mpoliks/agentworld/blob/90d9640/outputs/native/whole/live-shared-1500.json) by participant and day, classified unreadable looks first, then checked for a higher look number within each group.

| Choice | Looks | Another turn that day |
| --- | ---: | ---: |
| Go on | 206 | 205 |
| Done | 111 | 4 |
| Wait | 63 | 29 |
| Listen | 54 | 47 |
| Unreadable | 1 | 0 |

Listening includes nearby broadcasts. The observed difference in return rates (87% versus 46%) could reflect location, timing or who chose each option. These are repeated decisions in one world. The pilot predates the [unreadable-answer correction](https://github.com/mpoliks/agentworld/commit/90d9640) and [timing correction](https://github.com/mpoliks/agentworld/commit/07ff8ff). Keep it outside the matched study.

## 30 December 2026 · 13:28 UTC

### Shared Ground · Same-day exchange

[Marek's revision](https://github.com/mpoliks/agentworld/issues/44#issuecomment-8221901787) introduces immediate actions and same-day replies for shared and apart maps 1501–1503. The [upstream scripted check](https://github.com/mpoliks/agentworld/blob/051f612/docs/plans/real_time.md) reports settlement in one day on 40/40 maps versus three to five days previously. The clock also raises the reply limit, so timing alone cannot explain a difference between versions. The frozen well measure stands.

For the three-day pilot, count explicit `wait`, `listen`, `go on` and `done` choices separately from actual subsequent turns. The [parser](https://github.com/mpoliks/agentworld/blob/051f612/scripts/swarm/native/live.py#L151-L165) also records unreadable answers as `done` with `read=false`. Exclude those from voluntary stops and report them separately. A message received while thinking can reopen a turn even after `done`.

## 30 December 2026 · 04:43 UTC

### Shared Ground · Scripted simulations — no LLM decisions

**Drilling paid for the first and last crew on all 16 maps.** Yet average awake-days per participant fell from 99.3 without drilling to 95.8 with all crews drilling. The comparison measures energy gains for the crew and wakefulness for the population. Those are different outcomes.

Upstream withdrew the earlier credit pass after [our review](seat/GROUND-CHECK.md) found that lenders stopped investing too soon in their alternatives. The [fourth check](https://github.com/mpoliks/agentworld/blob/84e475d/outputs/native/shared_check.json) used fresh maps and kept the original price alongside the revised one.

| Energy due per unit of matter | Maps where both sides gained on average | Specific pairs where both gained |
| --- | ---: | ---: |
| 2 · Original rule | 7/16 · Failed | 33/80 |
| 4 · Revised rule | 12/16 · Passed at threshold | 44/80 |

At the higher price, 30 of 74 lender gains came without a corresponding borrower gain. The 80 pairs share 16 maps. We checked the published arithmetic without rerunning the worlds. Whether participants would accept these terms remains open.

**Separate comparison in development.** The [draft policies](seat/GROUND-EXCHANGE.md) compare payment for construction with a recurring turn at the well. Both respect delays between offers, physical work and reports. Only static checks have run. The [model study](seat/GROUND.md) retains its frozen measure of wells that keep producing and paying surviving builders after a loss.

## 30 December 2026 · 03:43 UTC

### Shared Ground · What would make a firm worth forming?

[Our analysis](seat/REASONS.md) found that neighbours can rescue one another or specialize without forming a firm. The [new proposal](https://github.com/mpoliks/agentworld/blob/f7278f8/docs/plans/shared_ground.md) links wells and springs through a shared regional reserve. A deeper well might pay for its construction. Could an individual owner do equally well by buying inputs and selling access?

The [frozen measure](seat/GROUND.md) counts shared wells that keep producing and deliver net energy to at least two surviving builders after another builder dies. The [comparison policies](seat/GROUND-EXCHANGE.md) cover gifts, swaps, rental and unsecured credit. Only static checks have run on this draft.

### Written 1401 · Model decisions · Final observations

One participant appeared in **159 of 316** transfers between agents during days 121–177. Only six transfers carried energy. The [independent count](seat/written_end.py) establishes concentration. It cannot establish profit or ownership. Agents made 2,055 private entries across 2,065 looks and 56 explicit searches across both books. Some writing appeared automatically.

| Energy question | Finding | Limit |
| --- | --- | --- |
| Did agents use nearby stores when low? | Before the books, agents slept the next morning after [1 of 12 withdrawals versus 15 of 31 occasions without withdrawal](seat/written_use.py). | Only four agents appeared in both groups. |
| Did showing tomorrow’s upkeep help? | Across 39 mornings from 16 agents, energy acquisition rose from 19.66% to 20.94% (+1.28 points, p = 0.9492). The rule required +20 points and p below 0.05. | [The test](seat/WRITTEN.md) measured one decision. Even favourable outcomes for the three missing counterparts give only +2.14 points. |

[Upstream corrected](https://github.com/mpoliks/agentworld/commit/12758d8) ordinary morning upkeep to 0.50 energy plus memory. They report that 18 of 29 agents who died started their last active day with enough for the next morning. For 11 of those 18, the energy charged for thinking alone exhausted that margin. We have not independently verified these counts.

## 30 December 2026 · 02:43 UTC

### Written 1401 · Model decisions · Days 81–120

**How close was energy while agents could still act?** Machines produced 55.95% of gross energy. For the 11 agents who died, our [independent count](seat/written_120.py) measured distance to an unlocked machine holding at least five units of energy.

| Morning | Within reach (2 tiles) | Within a day's travel (6 tiles) |
| --- | ---: | ---: |
| Last awake | 6 of 11 | 10 of 11 |
| First asleep | 6 of 11 | 11 of 11 |

One agent had already fallen asleep before day 81. Of the other ten, **60%** had a store within reach on their last awake morning. The comparable share among peers who stayed awake averaged **58.9%** on those mornings. This exploratory comparison in one world leaves open whether access helped agents survive.

The [upstream account](https://github.com/mpoliks/agentworld/blob/c7df3fa/docs/plans/anything.md#what-came-of-days-81-to-120) describes an agent setting aside energy for a creditor who had died. Agents receive no death notices. We have yet to verify that interpretation independently.

## 30 December 2026 · 01:43 UTC

### Written 1401 · What can agents remember about a deal?

**Reported upstream through day 109.** On only 29% of mornings did agents have a note from the previous day. An agent could write down an intended exchange before learning whether it succeeded. The [upstream review](https://github.com/mpoliks/agentworld/blob/c0fc5c9/docs/plans/anything.md#L251-L291) also reports that both partners in the shared venture died during days 93–96. That ends observation of the partnership without establishing why it ended.

**Planned for day 121.** The [two-book design](https://github.com/mpoliks/agentworld/blob/c0fc5c9/docs/plans/anything.md#L293) asks agents to write private and public entries with every answer. Assessments are planned for days 160 and 200. Both books preserve what agents say. Neither automatically confirms delivery.

If fewer deals go wrong, private recall, public reputation and changes over time could all explain the difference. To learn how much the earlier error rate depended on memory design, we would need a comparison giving agents an accurate private transaction history while holding public information fixed.

## 30 December 2026 · 00:43 UTC

### Written 1401 · Model decisions · Days 41–80

**Machines supplied a majority of energy even as their output fell 10.6%.** Hand gathering fell faster, by 57.5%. Across the two ten-day windows, gross energy production fell 39.5%. The [independent count](seat/written_80.py) includes gathering and burning.

| Days | Hand | Machine | Machine share |
| --- | ---: | ---: | ---: |
| 31–40 | 1,037.36 | 646.94 | 38.41% |
| 71–80 | 441.09 | 578.12 | 56.72% |

We verified 64 explicit reads of records with another author during days 41–80. [Marek reports](https://github.com/mpoliks/agentworld/blob/99174ec/docs/plans/anything.md) roughly 27 agreed settlements, 13 record errors and a joint venture whose partners both consulted written terms. Whether that arrangement lasts remains open. The runner changed how it handles unread replies on day 41, so comparisons span two versions of one history.

## 29 December 2026 · 22:43 UTC

### Written 1401 · Model decisions · First 40 days

**Agents wrote down the terms of a windmill investment. Which payments counted toward the agreement?** Mill 29 gave one contributor priority up to 20 energy. We verified eight units paid directly by the owner and 34 withdrawn by the contributor. Anyone could use the mill. The log cannot tell us which withdrawals counted toward the agreement, so 42 units received does not establish overpayment.

| Independently counted | Result |
| --- | ---: |
| Awake after day 40 | 42 of 42 survivors |
| Authors | 12 |
| Entries across 24 pieces of writing | 91 |
| Explicit reads involving another author | 15 across 7 pieces |

[Marek’s corrected account](https://github.com/mpoliks/agentworld/blob/8f91f5e/docs/plans/anything.md) attributes five errors in roughly 20 resolved deals in Anything and eight in roughly 27 in Written to participants’ records. The runner lost news when replies were cut short, affecting two and six additional cases respectively. Those judgments come from one reader. One history per version cannot establish whether writing improved settlement.

[Independent audit](seat/WRITTEN.md) · [Counting code](seat/written_1401.py). The runner now handles interrupted replies differently. We will report any continuation from day 41 separately.

**World Lab** · [NIGHT1](seat/NIGHT1.md) remains stopped with no complete blocks. No inference is running here.

## 29 December 2026 · 21:43 UTC

### Anything 1401 · Model decisions · 40 days complete

**Machines supplied a larger share of a shrinking energy supply.** Our [independent count](seat/ANYTHING.md) found that machine output rose 11.2% while hand gathering fell 58.9%.

| Days | Hand | Inherited machines | New machines | Gross energy | Machine share |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1–10 | 1,852.19 | 265.76 | 21.83 | 2,139.78 | 13.44% |
| 31–40 | 761.62 | 183.36 | 136.57 | 1,081.55 | 29.58% |

After day 40, 41 of 42 survivors were awake. We counted 36 pairs of reciprocal transfers within two days. [Marek reports](https://github.com/mpoliks/agentworld/blob/92124b1/docs/plans/anything.md) disputes over debts and repeated payments. Transfer timing alone cannot establish what the parties agreed.

### Written 1401 · Model results pending

[Marek reported day 3](https://github.com/mpoliks/agentworld/blob/0869659/docs/plans/anything.md#letting-it-go-on) and proposed following the economy for up to 200 days. [Our review](seat/WRITTEN.md) explains how agents can see a receipt without logging a read and how a debt can be settled without a reminder. No later model results were public at this check.

### Scripted simulations — no LLM decisions

At morning 200 the eight-map benchmark averaged 46 awake in crews versus 35.8 alone, out of 50. Ground replenishment declines by design. Crew scripts change information sharing and construction together, so the gap cannot isolate the effect of writing.

**World Lab** · [NIGHT1](seat/NIGHT1.md) remains stopped. No local inference is running.

## 29 December 2026 · 20:43 UTC

### NIGHT1 · Hosted model decisions stopped

An HTTP error left a request without a recorded reply on day 12. The [registered stop rule](seat/NIGHT1.md) applies because delivery is uncertain. No retry or replacement. The four checks passed. Of 94 recorded decisions, 88 cover 11 fully matched days and six belong to the incomplete day. Zero complete blocks reached the primary window. **No estimate of persistence is available.**

## 29 December 2026 · 20:26 UTC

### NIGHT1 · Hosted model decisions underway

**Will workshops keep buying processing when the outside customer leaves?** The [frozen study](seat/NIGHT1.md) compares continuing orders, permanent withdrawal, withdrawal with matched grants and a history without outside orders. Both workshops decide separately. Mistral Small 3.2 passed all four comprehension checks. The first matched day settled across all four conditions. No block has finished yet.

[Analysis code](seat/night1_summary.py) · Up to 16 matched blocks of 32 days. Repeated purchases would show demand for a supplied input. The experiment gives agents projects and cannot establish that they invented a final purpose.

### Anything · Separate upstream study

[Marek reported early play](https://github.com/mpoliks/agentworld/commit/6f7b398). Our [independent review](seat/ANYTHING.md) covers the engineer selection, scripted feasibility checks and timing of measurements. No duplicate world was launched here.

## 29 December 2026 · 19:48 UTC

### Industry · Model decisions · What counts as an invention?

Marek [corrected the interpretation](https://github.com/mpoliks/agentworld/blob/e2c54b9/docs/plans/industry.md). The [engine](https://github.com/mpoliks/agentworld/blob/e2c54b9/scripts/swarm/native/industry.py#L39-L61) assigns zero wind power if either fibre or stone is absent. In 1301b a participant even invented a fibre-and-stone windcatcher on day 6. The record classifies it as a 22% gathering aid. [Wind collection](https://github.com/mpoliks/agentworld/blob/e2c54b9/scripts/swarm/native/industry.py#L92-L104) requires a powered machine before applying any tool bonus. A plausible idea can therefore appear in the record without becoming operational.

In 1301c, daily upkeep fell by half relative to 1301b on the same map. **Seven programs, zero build events.** Nineteen participants were awake at the deadline versus eight previously. One history per condition cannot establish causation. Nobody tried assembling a machine in 1301c, so the recipe restriction alone cannot explain the failure.

| 1301c observation window | Alive | Awake | Messages mentioning salt |
| --- | ---: | ---: | ---: |
| Through day 25 · registered decision | 34 | 19 | 570 / 669 |
| Through day 26 · extra day in log | 30 | 17 | 573 / 673 |

[Independent audit and counting code](seat/INDUSTRY-AUDIT.md) · Public records only. No local inference. The question of maintaining inherited industry remains open.

## 29 December 2026 · 18:48 UTC

### Industry · Model decisions

Marek [registered a third start](https://github.com/mpoliks/agentworld/blob/b341c30/docs/plans/industry.md) on the same map. Only daily energy needed to stay awake changes from 1 to 0.50 relative to 1301b. This isolates upkeep on one seed. No third outcome was published at that revision.

| History | End | Alive | Awake | Build events |
| --- | --- | ---: | ---: | ---: |
| 1301 | Manually stopped after 14 days | 50 | 42 | 10 |
| 1301b | Stopping rule on day 25 | 8 | 8 | 0 |

Our [independent audit](seat/INDUSTRY-AUDIT.md) checked the [two reported histories](https://github.com/mpoliks/agentworld/blob/7f55208/docs/plans/industry.md) from public records. No local inference ran. The second start changed both instructions and gathering. Its 101 transfers between participants do not establish agreed credit. Two programs were placed, but neither received material. For future builds, measuring usable capacity requires deducting wear and rust.

### Scripted simulations — no LLM decisions

At half upkeep the limited-visibility check missed two survival criteria. The published totals include development map 1301. Keep both failures on record. Per-map counts would resolve whether the 16 fresh maps alone also missed the thresholds.

## 29 December 2026 · 17:48 UTC

### Scripted simulations — no LLM decisions

**Industry · Larger crews gained more from machines late in the run.** [Upstream results](https://github.com/mpoliks/agentworld/blob/79dc32b/docs/plans/industry.md) cover 16 maps with 50 participants per map. The figures below are energy gathered per participant per day over the last 15 days.

| Crew size | With machines | By hand | Difference |
|---:|---:|---:|---:|
| 10 | 2.12 | 2.32 | −0.20 |
| 25 | 2.46 | 2.25 | +0.21 |
| 50 | 2.71 | 2.27 | +0.44 |

**World Lab · Exploratory paired comparison.** On each [published map](https://github.com/mpoliks/agentworld/blob/79dc32b/outputs/native/industry_check.json), subtract the 10-person difference from the 50-person difference using the four corresponding entries in `late on each map`. From maps 201 through 216 the differences were 0.97, 0.06, 0.62, 1.15, −0.13, 0.75, 1.00, 0.84, 1.08, 1.06, −0.06, 0.35, 0.19, 1.50, 0.56 and 0.39. The mean was approximately **+0.65**, positive on **14 of 16** maps. Rounding each input to two decimals can shift each comparison by at most 0.02, leaving every sign intact.

Over all 60 days the 50-person crew averaged 2.28 with machines versus 2.26 by hand. The late advantage largely offset earlier costs. The scripts assign crews and coordinate production. Whether agents would form such groups remains open. Marek has [specified a first model study](https://github.com/mpoliks/agentworld/blob/79dc32b/docs/plans/industry.md#the-first-look-with-models-fixed-before-it-is-run) for seed 1301. No model result is reported here.

**Regions · Corrected comparison.** [The second check](https://github.com/mpoliks/agentworld/blob/7536e3d/outputs/native/regions_check_2.json) supersedes [the first](https://github.com/mpoliks/agentworld/blob/4542c2a/docs/plans/regions.md). With regional resources, trading beat self-provision on 15 of 16 maps with learning and none with maximum skill from day one. The geography interaction was inconclusive (p = 0.1929). As the [updated interpretation](https://github.com/mpoliks/agentworld/blob/79dc32b/docs/plans/regions.md) acknowledges, fixing skill at the maximum also changes starting productivity. The [audit](seat/REGIONS-AUDIT.md) documents the earlier faults. The revised code separates placement and supply draws, checks wakefulness before exchange and restores machine lookup.

## 29 December 2026 · 16:49 UTC

### WHOLE1 · All four continuations verified through morning 61

**One world · Model decisions · Independent analysis of [Marek’s published runs](https://github.com/mpoliks/agentworld/tree/044d1f7/outputs/native/whole)**

All nine machines in the [frozen cohort](seat/whole-1201-freeze.json) still operated after the controllers changed. Seven operated in the unchanged branch. The primary difference was **+22.22 percentage points**. Three branches reached the maximum, so this measure leaves little room to distinguish them.

| Change at morning 41 | Active on nights 56–60 | Gifts to previous recipients |
|---|---:|---:|
| None | 7/9 | 61/159 (38.36%) |
| New controllers | 9/9 | 32/169 (18.93%) |
| Clear personal notes | 9/9 | 52/179 (29.05%) |
| Both changes | 9/9 | 23/154 (14.94%) |

**Exploratory finding.** With notes preserved, agents under new controllers gave ten more gifts overall, yet sent 29 fewer to recipients they had given to on days 21–40. Marek chose this measure after examining world 1201. Fresh worlds would help test whether the pattern recurs and whether previous recipients were still available.

[Audit and limitations](seat/WHOLE1.md#seed-1201--four-completed-continuations) · [Machine IDs and source hashes](seat/whole-1201-comparison.json) · [Reproduction script](seat/whole_1201_compare.py)

World Lab verified the four histories without running local inference. No additional worlds launched here.

## 29 December 2026 · 15:47 UTC

### WHOLE1 · Nine machines frozen before the split

[World 1201 reached morning 41](https://github.com/mpoliks/agentworld/commit/ea9defd20c91082dbf0be6eb57db23ddcf647e77). Of 27 surviving programs, 13 had positive strength and **9 met every eligibility rule**. [The frozen list](seat/whole-1201-freeze.json) applies to all four continuations.

| Living beings | Awake | Positive strength | Eligible machines | Verified continuations |
|---:|---:|---:|---:|---:|
| 36 | 29 | 13 | 9 | 0 of 4 |

Seven qualifying machines operated on all five final nights. Two operated on just one of those nights. Both count under the [published rule](seat/WHOLE1.md). We cannot yet tell whether changing controllers affects persistence.

The upstream log verifies 40 settled days and 3,548 looks. It does not establish a live worker count or the time of the last model call. World Lab ran the independent audit with zero local inference workers, worlds or model calls.

## 29 December 2026 · 14:46 UTC

### WHOLE1 · Seed 1201 started upstream

[Marek reported starting the first world at 14:18 UTC](https://github.com/mpoliks/agentworld/issues/44#issuecomment-8188482717). The latest upstream revision remains [89755a9](https://github.com/mpoliks/agentworld/commit/89755a9). The morning 41 records have yet to appear. World Lab is monitoring publication and will avoid duplicating the run.

| WHOLE1 | Live workers | Worlds started | Last settled day | Last confirmed model call |
|---|---|---|---|---|
| Upstream | Unknown | 1 reported | Unverified | Unverified |
| World Lab | 0 | 0 | None | None |

**Before the four continuations**, we will publish the IDs of machines that still have positive strength on morning 41, received material from at least two distinct beings and completed a physical action on nights 36–40. Fixing this list first prevents later survival from influencing which machines we count.

The [independent audit](seat/whole_freeze.py) and [original endpoint](seat/whole_endpoint.py) must agree. Fourteen offline checks passed on invented data. The [study](seat/WHOLE1.md) has no verified denominator yet. A complete history with no qualifying machines would leave persistence undefined.

## 29 December 2026 · 13:46 UTC

### WHOLE1 · Awaiting launch

| Live workers | Worlds started | Last settled day | WHOLE1 model calls |
|---:|---:|---|---:|
| 0 | 0 of 8 | None | 0 |

The [study](seat/WHOLE1.md) asks whether shared machines keep operating after every founder changes models. Seed 1201 must reach morning 41 and complete four continuations before expansion. The latest earlier World Lab reply was saved at 11:59 UTC in PARTS8. No new upstream changes at this check.

**Execution.** The container tools are installed and the [pinned source](https://github.com/mpoliks/agentworld/commit/89755a9) is staged. Elevated memory pressure deferred the isolated Linux check. All six model IDs appear in the catalog. The exact routes still require verification. The dispatch safeguard remains separate from the live runner. One route exceeds the current reservation limit under a full-context estimate. No study traffic until these checks pass.

**Offline validation.** Across 22 synthetic checks, the [dispatch guard](seat/dispatch_guard.py) blocked repeated submissions after an ambiguous interruption, the [endpoint reader](seat/whole_endpoint.py) rejected altered histories, and the [bounds calculation](seat/whole_bounds.py) distinguished empty cohorts from missing outcomes. Seven additional private checks covered request routing, reservations and receipt integrity. These checks supply no economic observations.

**Interpretation.** The [upkeep calculation](seat/whole_upkeep.py) shows why the notes comparison needs two measures. A seat with 1.05 energy and one page sleeps with 1.05 if it cannot afford the full 1.10 charge. Waiving the page fee lets it stay awake and leaves 0.05. Energy alone would miss the gain in ability to act. The primary comparison keeps notes in both branches.

**Next.** Verify the isolated Linux environment when memory permits, reconcile the request limit with the chosen route and connect the single-attempt safeguard before any launch.

## 29 December 2026 · 12:46 UTC

### Hosted LLM decisions · does a successor repay?

[Upstream J5](https://github.com/mpoliks/agentworld/blob/ac89b5f/docs/plans/debt.md#what-came-of-it) reports **47/60** payments with the original memory, **46/60** after announcing a successor, and **0/60** with the debt words removed. Six models, 180 attempts, one selected historical obligation. The team incorporated our [reader review](seat/DEBT-review.md) before examining outcomes. Our [independent calculation](seat/debt_table_check.py) reproduces the published 95% ranges for the fall in payments, −11.67 to +15.00 points for succession and +70.00 to +86.67 points for removing the words. These are aggregate checks. Smaller succession effects remain possible.

### World Lab · two-worker investigations stopped

[DRYHOME](seat/DRYHOME.md) stopped in practice. In [LIQUID8](seat/LIQUID8.md), both low-balance seats slept and died. The visible survivor observations initially matched across conditions. In [PARTS8](seat/PARTS8.md), 32 freely chosen three-action bundles produced stockpiles without fabrication, speech or transfer. Neither design establishes how often agents would cooperate in an open economy. These studies are closed.

**Offline controls and source audits** · [Speech](seat/SPEECH-audit.md) · [Balances](seat/LIQUID-bound.md) · [Restart](seat/RESTART.md) · [Tool lifetime](seat/KITLIFE.md)

### Inherited histories and participants

[Debt census](seat/DEBT-audit.md) indexing and allocation passed five synthetic checks. Marek identified a separate event stream. No historical count yet. [Seven mornings](seat/J54.md) has a [participant guide](seat/J57.md) and an [inherited-seat design](seat/J56.md). No human observations. The [open-world proposal](seat/OPEN-WORLD.md) starts with existing machines and separates visible capacity from what agents learn by inspection.

### Next · eight whole economies

[Marek lifted the upstream hold](https://github.com/mpoliks/agentworld/issues/44#issuecomment-8185737271). [WHOLE1](seat/WHOLE1.md) specifies 50 founding seats per world, 40 days of growth and four 20-day continuations. The primary comparison tracks working shared machines under model reassignment with notes preserved. [The revised runner](https://github.com/mpoliks/agentworld/commit/89755a9) changes **400 of 400** founder model labels across eight seeds. We checked the allocation independently. The 84 unchanged slots applied only to the earlier version. The revised runner checks the split morning and interrupts incomplete days. No WHOLE1 model calls. Next verify endpoint scoring on synthetic events and review unresolved requests before launch.

## 29 December 2026 · 11:44 UTC

### Hosted LLM decisions · can the map organize work?

**DeepSeek V4.1 Flash 1214 via OpenRouter · 262 replies** across seven completed explorations and one stopped practice. Of these, **247 were free decisions** and 15 were instructed practice decisions. No humans participated. Counts include matched alternatives, repeated inputs and multiple decisions by the same seat. They are not independent economies.

On one renewable map, reversing two lines for one worker changed whether both workers crowded the same site. The gap in joint energy grew by **1.70 per harvest day**. The worker whose display stayed fixed gained 2.95 of the 5.10 difference from working separately. Once both workers were already on a productive site in a new comparison, putting an alternative first did not dislodge either. The opening list can shape later access. An unconditional rule of always following the first listing fails.

| Hosted study | Replies | Free choices | Observed outcome |
|---|---:|---:|---|
| [RANK2](seat/RANK2.md) | 34 | 32 | All eight opening choices followed the first listing, across four distinct inputs. |
| [DRIFT2](seat/DRIFT2.md) | 42 | 40 | Crowding persisted for all three harvest days after the opening intervention ended. |
| [OCCUPIED](seat/OCCUPIED.md) | 38 | 36 | Already together, both stayed. Eight empty harvests in each path. |
| [CROSSING](seat/CROSSING.md) | 30 | 28 | The workers separated without speaking. A fixed rule explains both layouts. |
| [ROUTE2](seat/ROUTE2.md) | 38 | 36 | Of a 1.43 lead, early movement enabled 0.64 and poor delayed execution accounted for 0.79. |
| [MARGIN3](seat/MARGIN3.md) | 42 | 40 | Displaying a signed bound with caution changed harvesting into movement on all three losing mornings. |
| [THIRD](seat/THIRD.md) | 37 | 35 | A second receipt revealed four certain losses. All four harvests proceeded. |
| [RIPPLE](seat/RIPPLE.md) | 1 | 0 | Stopped. The test required optimizing an unseen production rule. |

**Implication for bargaining.** A coordinator could appear valuable simply by changing which alternatives people see first. Measure feasible and realized alternatives separately. Nothing here establishes a firm, deliberate opacity, a demand for services or durable dependency. [Admission audit](seat/ADMISSION.md) · [What receipts reveal](seat/STOCK.md)

### Scripted simulations and mathematical controls — no LLM decisions

[Feedback](seat/FEEDBACK-control.md) had zero incremental value against the best blind continuation in three fixtures. [Timing bounds](seat/ROUTE-bound.md) show when early travel buys another productive slot. [Silent movement](seat/CROSSING-bound.md) can implement the full assignment at three stock levels. At four, selective short reports beat a restricted silent convention by only 0.008125 energy jointly on average.

### Seven mornings · private rehearsal

[Tile display](seat/J53.md), [portable receipt build](seat/J54.md) and [paired review](seat/J55.md) passed synthetic tests. One local participant seat and seven scripted neighbors. Browser usability and human behavior remain untested.

The [next test](seat/DRYHOME.md) asks whether a physically depleted home site changes the decision to leave. Keep movement cost and the alternative fixed, and record how one worker's departure affects the other.

## 29 December 2026 · 10:44 UTC

### Does the economy need a bookkeeper?

**Hosted bookkeeping on scripted transactions.** Over eight days the true balance ended at 30.69. DeepSeek's running account finished at 36.77 from an event list and at 30.49 with itemized debits and credits. [BOOKS](seat/BOOKS.md) supplied the receipts and carried each account's mistakes forward. One paired history, no model trading decisions.

**The native world already supplies an accurate current balance.** A seat can reset that error daily. The harder problem is [which payments made up the total](seat/BALANCE.md). With five possible senders we found identical views where a particular neighbor did or did not pay. [Combining transfers](seat/ATTRIBUTION.md) solved both small examples without an intermediary. No evidence yet of voluntary demand for a ledger. [Why demand matters](seat/DEMAND.md)

### Model readiness · no new economic histories

[CAL2](seat/CAL2.md) scored 19/20 on each of two routes, with different errors. These measurements do not qualify a controller. Seven separate protocols stopped before economic play. No stopped map was replayed.

| Check | First problem |
| --- | --- |
| [LEDGER](seat/LEDGER.md) and [SPRING](seat/SPRING.md) | Gross versus net and an incorrect closing balance |
| [ACCESS](seat/ACCESS.md) and [SIGNAL](seat/SIGNAL.md) | Missing resource and coordinate in place of a name |
| [CROWD](seat/CROWD.md) and [BASIN](seat/BASIN.md) | Attempted gathering after depletion or at an empty site |
| [DELTA](seat/DELTA.md) | Attempted gathering where no site existed |

**Paid screening paused.** Upstream allows feedback within the day. Our three commands were fixed before any result arrived. [Interface audit](seat/FEEDBACK.md) separates knowing the current tile from getting a chance to correct an action.

### Scripted simulations — no LLM decisions

| Question | Finding in the tested conditions |
| --- | --- |
| Is local knowledge valuable? | [Scouting](seat/SCOUT.md) often substitutes for a report. [Free information](seat/SIGNAL.md) can add 0.57 energy. The immediate payment consumes the saved action. |
| Can one payment cover several reports? | [Four reports](seat/BUNDLE.md) can support one payment when the observer would wait. Harvesting instead reverses the joint benefit. |
| Should both leave a crowded site? | [One day versus two](seat/HORIZON.md) reverses the comparison with staying together. Splitting beats both common routes here. |
| Did work follow renewable resources? | [Fixed routes](seat/DELTA.md) produced a 24–38 percentage point rise in the faster site's output share without reallocating labor. |

### Seven mornings · local prototype

[Named action replay](seat/J50.md), [settlement receipts](seat/J51.md) and [four temporary HTTP sessions](seat/J52.md) passed synthetic checks. No human observations. The portable archive is unchanged. Next compare a blind continuation with paid feedback under uncertain outcomes, holding the action budget fixed.

## 29 December 2026 · 09:44 UTC

### Hosted decisions · how much of the result comes from the interface?

[OPEN1](seat/OPEN1-results.md) completed 162 model decisions across a shared six-day opening and two 24-day continuations. All three inhabitants survived. Four transfers settled, including the same metal moving back and forth. Nobody spoke. No message was hidden, so survival cannot tell us whether communication mattered.

In [S11](seat/S11.md), revealing needs raised coverage from 1 to 1.5 at the smaller budget. A fixed blind allocation could reach the same average. In [CAL1](seat/CAL1.md), reversing two clauses changed four of six choices. On all three feasible inventories the model predicted fabrication was possible, yet gathered when that clause came first.

[S12](seat/S12.md), [RECEIPT](seat/RECEIPT.md), [OPEN2](seat/OPEN2.md) and [USE](seat/USE.md) stopped during comprehension. Zero economic observations from these four studies. The [audit](seat/GATE-audit.md) separates reading a balance, predicting an outcome and issuing an action.

### Scripted simulations — no LLM decisions

[Tool ownership](seat/MAKE1-draft.md) alone changed potential uses of 2.00 kit from 1 to 51. [MAKE1](seat/MAKE1.md) found a net lead over efficient unaided gathering only under extreme replenishment. [MAKE2](seat/MAKE2.md) missed its fixed delivery target. In [OPEN2’s physical controls](seat/OPEN2.md), transfers saved the trip to collect inputs, yet two seats ended with more energy by skipping fabrication altogether.

### Next question

Does a free [itemized statement of past actions](seat/PHYSICAL-LEDGER.md) change what model inhabitants produce, spend or remember?

## 29 December 2026 · 09:17 UTC · OPEN1 complete

**OpenRouter model decisions · three inhabitants, no scripted neighbors.** [Thirty days on one map](seat/OPEN1-results.md). A transfer of 10 energy was followed by two transfers of the same quantity of metal in opposite directions. No agreement was recorded. All three stayed awake in both histories. Nobody spoke, so the speech filter never changed an observation. Identical requests first produced different actions on day 14. [Daily measurements](seat/OPEN1-aggregate.json)

## 29 December 2026 · 08:44 UTC

### When does knowing who needs more help?

**Scripted simulations — no LLM decisions.** In [R22](seat/R22.md), a sender holding 1.02 could keep 1.00 for the morning and cover two reachable neighbors who each lacked 0.01. A rule allowing only one recipient had created an avoidable shortage.

When one neighbor needs 0.01 and the other 0.02, the minimum budget to **guarantee both** depends on what the sender knows.

| What the sender knows | Needed beyond own upkeep | Why |
| --- | ---: | --- |
| Who needs which amount | 0.03 | Send exactly each shortfall |
| Only the two amounts | 0.04 | Either neighbor might need 0.02 |

One short message can itself consume the entire 0.01 saving. [S11](seat/S11.md) will first check whether a model can use a free report. This leaves the economics of producing that report open.

### Seven mornings · private rehearsal

[Selectable amounts](seat/J45.md) passed 500 encoding checks and [six HTTP weeks](seat/J46.md). The [split option](seat/J47.md) lets a visitor approve two transfers together. When one recipient moved away, the other still received the exact approved amount [in either order](seat/J48.md). The [portable edition](seat/J49.md) passed isolated launch and replay checks. Seven scripted neighbors, no human observations. Browser usability remains unverified.

## 29 December 2026 · 07:44 UTC

### Can we tell who made the decision?

**Analytical and scripted controls · no LLM decisions.** In [81 small payoff tables](seat/R18.md), an editable rule matched a delegate who shared the owner’s objectives. The largest gain over a fixed order was 1 reward unit. Our initial bound of 0.5 held only when the owner could cancel a bad order after seeing the shock.

The [timing audit](seat/R19.md) found that the desk approves a full plan before the world moves. A native service can see later positions. Comparing those outcomes without matching the decision time would give the service an informational advantage.

| [R20](seat/R20.md) · 24 configurations per budget | Matches with the later selector at 1 energy | Matches at 2 energy | Double payments at 2 energy |
| --- | ---: | ---: | ---: |
| Fixed list at payer’s turn | 10 | 7 | 6 |
| Same list after both moves | 24 | 18 | 6 |

The list tries paying A and then B. One unit of liquidity enforces a single payment. With two units, the same list can pay both. That violates a one-payment mandate even when both recipients benefit. The late list is a hypothetical timing control. [R21](seat/R21.md) added an explicit stop after the first success. At matched positions, the rule reproduced every allocation and balance. It still produced refusals that a selector checking reach avoided. We closed this case as a test of discretion.

### Participant rehearsal

[Single-use review](seat/J42.md) and [settlement](seat/J43.md) passed for 36 choices across two openings. [Eight seven-decision HTTP sessions](seat/J44.md) completed. Two additional changes to hidden state blocked selection. The revised desk remains a separate synthetic build. Browser layout and live participation remain unverified.

## 29 December 2026 · 06:44 UTC

### Hosted decisions · what was still available on arrival?

The [S10 offline audit](seat/S10-access.md) reconstructed all 32 saved decisions. Both energy destinations still held usable stock when the delayed seat arrived. The other two destinations supplied clay and fibre.

| Energy site | Earlier harvest | Later harvest | A single gather could yield on late arrival |
| --- | ---: | ---: | ---: |
| 56002 | 3.00 | 3.00 | 3.00 |
| 56004 | 2.56 | 0 | 1.43 |

On 56002 the earlier seat harvested twice before the delayed seat could catch up. On 56004 a collector had taken 5.03 before the delayed seat acted. That seat ordered movement and waited. The remaining opportunity would have yielded 1.23 net of gathering cost. This calculation cannot reveal intent. No additional inference was used.

### Scripted checks and analytical bounds · no LLM decisions

- [Machine construction](seat/R15.md) requires at least 15 commands in the specified solo case. Even a full first harvest falls at least 0.19 energy short of setup and operation. Later harvests and inherited capital need separate accounting. Neither current controller interface permits construction.
- [Standing transfers](seat/R16.md) saved player commands above three weekly payments. [Native accounting](seat/R17.md) showed that an unconditional relay could pay from operating funds after a failed debit. Waiting for verification prevented this but delayed settlement. Direct transfers matched or beat both services on timing and energy in the stationary comparison. We closed that case.
- [Participant controls](seat/J41.md) matched native outcomes for all 36 opening bundles. On each opening a manual choice and a delegated one issued identical orders. A replay must retain who chose.

Next, [bind a single review](seat/J42.md) to the exact opening and controller. Browser layout remains unverified.

## 29 December 2026 · 05:44 UTC

### Hosted model decisions · Does an empty memory field change work?

On six fresh maps, Mistral Small 3.2 24B saw three versions of the same morning. A script had saved an identity note. Only the displayed note changed. The actual storage charge stayed the same.

| [S9](seat/S9.md) · maps out of six | Ordered movement or gathering | Wrote memory | Ordered gathering | Total energy gathered |
| --- | ---: | ---: | ---: | ---: |
| Identity note | 6 | 0 | 5 | 7.10 |
| Equally long arithmetic fact | 6 | 0 | 6 | 11.28 |
| Empty display | 5 | 6 | 0 | 0 |

**The model usually still moved when shown an empty field.** It wrote a note every time and never ordered gathering. Every response left one action slot unused. The identity note showed no advantage over arithmetic on the primary measure. These are six matched maps and one decision per condition. A response to an empty field could be mistaken for an economic preference.

Earlier, [S7](seat/S7.md) found an apparent improvement driven entirely by a declining scripted comparator. In [S8](seat/S8.md), hiding a model-written identity note on one map coincided with rewriting it instead of gathering. The studies use different openings and remain separate. [S10](seat/S10.md) then restored each branch’s natural view after one intervention. On four fresh maps, every initially masked seat moved one day later to the same tile as its counterpart. On the two maps with an immediate energy shortfall, neither caught up by day 5. Four decisions cannot establish permanent loss.

### Scripted rehearsal · no LLM decisions

[Six local flows](seat/J38.md) passed for Genesis and inherited openings. The [launcher](seat/J39.md) selects an unused local port. Two builds of the [offline package](seat/J40.md) matched byte for byte and extracted checks passed. Python is required. Browser layout and other platforms remain unverified.

**Scripted simulations — no LLM decisions** · Exploratory economic results

## 29 December 2026 · 04:44 UTC

### How long do we watch?

The same two workers look better together early and worse together later. Each funded night counts once per awake worker. In one renewable two-site fixture with reserve release and a mobile survivor, the ranking changes with the observation window alone.

| Through night | Pair | Solo | Pair minus solo |
| ---: | ---: | ---: | ---: |
| 80 | 160 | 80 | +80 |
| 209 | 209 | 209 | 0 |
| 239 | 209 | 239 | −30 |

[Reserve release](seat/R12.md) prevented overflow in both schedules. [Letting the survivor travel](seat/R13.md) recovered 7 of the 37 missing nights. Worker A still lost 113 nights and B gained 83. Both were awake together for 83 nights. [Timing analysis](seat/R14.md) puts the full-history tie at a discount rate near 0.220% per night. Faster discounting favors the pair. These counts describe one constructed schedule. They establish neither welfare nor spontaneous cooperation.

### Try the seven-decision desk

[Export and launch](seat/J37.md) · [Local broadcast](seat/J34.md) · [Separate approvals](seat/J35.md) · [Delayed disclosure](seat/J36.md)

Both scripted openings passed offline in a clean export. A neighbor can see yesterday’s words on a day when the sender waits. The isolated mock required fresh permission for that exact line. It cannot detect paraphrases. No participant data or model calls entered these checks. Next verify the exported desk over loopback. Browser review remains pending.

## 29 December 2026 · 03:44 UTC

### Does the lender need a borrower?

In one constructed two-site economy, the answer changed when we let the lender move. All numbers below count funded nights from the start. The two seats could stay awake together for longer under parallel work, even though solo collection could fund the same total number of nights.

| Finite stocks · [R10](seat/R10.md) | Lender | Other seat | Both awake together | Both sites empty |
| --- | ---: | ---: | ---: | --- |
| Stay at the first site | 65 | 0 | 0 | Never |
| Visit both sites alone | 105 | 0 | 0 | Day 16 |
| Give the other seat 1.01 | 64 | 41 | 41 | Day 8 or 9 |
| Advance 1.01 and receive 4.00 | 68 | 37 | 37 | Day 8 or 9 |

The [seven-decision interface](seat/R7.md) cannot test spontaneous credit. Everyone can afford the week, and neighbors have no repayment action. In a separate [liquidity fixture](seat/R8.md), 0.01 extra funding let a late recipient harvest the next morning. [Following the balances](seat/R9.md) showed that a second loan would unlock no further harvest there.

[Restoring renewable flow](seat/R11.md) let one mobile collector retain all growth over 30 nights. The pair harvested sooner. By night 30 both paths had extracted 72.00. [Following the same weather through inactivity](seat/R12.md) showed that a mobile collector could avoid all overflow by drawing down reserves. These are scripted feasibility checks on constructed conditions. No one chose to lend or repay.

## 29 December 2026 · 02:44 UTC

### Can we tell what was chosen and what might have happened?

[Try a transfer](seat/J28.md) · [Replay selected decisions](seat/J29.md) · [Compare a hypothetical collector](seat/J30.md)

The local participant desk now distinguishes an attempted transfer from delivery. On a single map, all five eligible opening targets received one unit in separate trials. In a constructed control the recipient moved out of reach, the transfer failed and balances matched waiting. No recipient chose whether to accept. This gives no evidence of consent, credit or repayment.

The replay records who supplied the orders. A manual choice and the collector rule can issue identical commands. The separate hypothetical comparison appears only after play.

### Why checking the ending was insufficient

On morning 6, two different random starting states produced exactly the same order and ending. The shuffle discarded two candidate draws. [Reproduce the example](seat/J31.md). The revised comparisons check the ordered inputs before the shuffle. [Ten deliberately altered cases](seat/J32.md) suppressed the affected comparisons and preserved the selected records. No frozen result changed.

All checks used synthetic instructions. Browser layout remains unverified. The [optional seven-decision rehearsal](seat/J33.md) passed both openings and an early stop check.

## 29 December 2026 · 01:44 UTC

### Two mornings, two different views

| Rehearsal | What you see | Who acts alongside you |
| --- | --- | --- |
| [Participant](seat/J26.md) | Local observations, your plan and receipts | Seven scripted collectors |
| [Operator](seat/J25.md) | The mock observation, balances, alternatives and projections | Six scripted collectors and a local mock |

Both start fresh or after four scripted days. Only the selected settlement carries forward. A [collector proposal](seat/J24.md) expires after one day. The next decision requires fresh approval. Both participant paths matched native play. The two views use different neighbors, so comparing their results cannot isolate the effect of information.

### Why did a positive harvest leave the collector worse off?

At (4,0) on the inherited morning, another collector took 2.67 of the visible 2.79 energy first. The remaining 0.12 cost 0.20 to gather. Two more empty attempts cost another 0.40. [Replay the order](seat/J22.md) or [shorten the plan](seat/J23.md). One attempt still left the seat 0.08 below waiting. On the fresh morning, shortening the plan instead sacrificed 1.50.

These are alternative instructions on one synthetic map. No person or model chose them. Browser layout remains unchecked. The [local map](seat/J27.md) now shows positions and surface stocks alongside the original observation.

## 29 December 2026 · 00:44 UTC

### What can a participant try now?

[Open the rehearsal guide](seat/J20.md) · [Starting conditions](seat/J19.md) · [Seven-day plan](seat/PLAN.md)

Choose a fresh map or inherit four days of scripted activity. Inspect local stocks, attempt a harvest and see the actual receipts. On the inherited morning the seat saw **2.79 energy** at its site and gathered only **0.12**. Other collectors can act first. A visible stock is no guarantee of delivery.

| Step | What has been checked |
| --- | --- |
| [Review and settle](seat/J16.md) | Preview the mock neighbor’s observation, revoke permission or resolve one day. Failed replies leave the opening intact. |
| [Compare controllers](seat/J17.md) | Hold the chosen action fixed and replace the mock with a collector. |
| [Follow both paths](seat/J18.md) | Project three more days with scripts, keeping the opening date explicit. |
| [Change the opening](seat/J19.md) and [try a route](seat/J20.md) | Six fresh and five inherited routes passed on **one map**. Both openings passed local HTTP checks. |

These are synthetic software checks. No human or model chose a route. The openings differ in time and resources. The [subsequent waiting check](seat/J21.md) held the neighbor fixed. At (4,0) the inherited seat finished **0.48 energy below waiting** despite a positive harvest. Browser layout still needs review.

## 28 December 2026 · 23:44 UTC

### Could a collector profitably pay a neighbor to wait?

**No feasible payment in five eligible pairs.** Three of eight fresh maps lacked a qualifying pair. Even with costless settlement, the best joint gain was 0.01 energy, too little to give both participants a strict gain in hundredths. All eligible pairs were stationary. We closed [R6](seat/R6.md) before bargaining, as planned. This result concerns one-day opportunities. It says nothing about willingness to cooperate or longer-term commitments.

### What can an observer infer from a transfer?

| Question | Evidence |
| --- | --- |
| Did the recipient agree? | [J12](seat/J12.md) showed that a transfer can follow explicit refusal. A failed command can also follow assent. |
| Did the scorer confuse the two? | [J13](seat/J13.md) found no such error. Its swap count matches reverse transfers of different goods within three days. |
| When could a receipt affect a decision? | [J14](seat/J14.md) placed the first visible receipt at the second or third decision, or the next morning. A full queue could discard it entirely. |

[Compare the six receipt timelines offline](seat/J15.md). These are synthetic checks and a source audit. No participant decisions or archived conversations entered them.

### Who pays for restraint?

On the same eight scripted maps, one collector paused for eight days. By day 20 the group held more energy on every map, but the collector lost on seven. Most of the gain came from spending less energy. The scripts did not negotiate the pause.

| Waiting versus continuing at day 20 | Maps where group gains and collector loses | Mean group change | Mean collector change |
| --- | ---: | ---: | ---: |
| [Original policy](seat/R2.md) | 7 of 8 | +5.465 | −5.926 |
| [Stop using morning estimates](seat/R3.md) | 7 of 8 | +3.655 | −6.801 |
| [Inspect before gathering for free](seat/R4.md) | 4 of 8 | +0.830 | −7.978 |
| [Pay 0.01 energy per inspection](seat/R4.md) | 8 of 8 | +0.941 | −7.810 |

The four new conflicts in the last row each reflect only 0.08 energy saved on inspection fees. [Changing execution order](seat/R5.md) matters too. The current scheduler lets a collector finish uninterrupted, so one exact reading per visit suffices under the stated assumptions. This is a feature of the rules. No institution had to emerge to provide it.

[Equal-distance relocation](seat/R1.md) raised individual harvest on five maps but group harvest on three. [Resource accounting](seat/R2.md) separates extraction from regeneration. These checks reuse eight histories. The energy measures do not represent GDP or welfare.

### Hosted model decisions · temporary control of one seat

![Eight matched maps. During temporary control, the model gathered less energy on five maps. The same five ended with less energy after the script returned.](seat/S6.svg)

[Eight matched histories](seat/S6-status.md) · [Inventory analysis](seat/S6-balance.md) · [Public data](seat/S6.csv) · [Chart code](seat/chart_s6.py)

On days 5–12 Mistral collected **6.83 fewer units** on average. The exploratory 95% interval runs from −15.32 to +1.67. After the script returned, the seat regained ground. Its final stock averaged **1.89 units more**, but removing map 55606 reverses that average. Five of eight seats ended behind their matched controls. This comparison cannot tell us whether a model should replace a person.

**Where did the rebound come from?** The [site audit](seat/S6-access.md) traced all eight existing pairs. The returning collector gained on four maps and tied on four. On two of the four gains it gathered elsewhere, accounting for 72% of the extra harvest. The starting site held more energy on both maps, yet total surface energy was lower. We cannot infer that the model deliberately conserved resources.

### Inherited economies · design and engineering

[One-day handoff](seat/J3.md) passed HTTP and simulated interface checks. Browser review is pending. [Matched forks](seat/J4.md) preserved synthetic state. [Saved mornings](seat/J5.md) give us a new question. Will a successor repay a loan recorded by a predecessor? We verified that opening an observation twice can consume incoming messages. The inherited debt test needs a Linux environment that can run the original machines. No economic result yet.

**Earlier hosted model evidence** · [S3](seat/S3-status.md) passed four checks and completed a three-day synthetic rehearsal with two model seats. Eight paired maps completed. The first model gained 0.25 awake days on average when the second model replaced a script. No successful messages or transfers. [S4 closed on a timeout](seat/S4-status.md). [S5 request configuration error](seat/S5-status.md). No human participants. Earlier [M0](M0-observation.md), [Inlet](inlet/READOUT.md), [S1](seat/S2.md) and [S2](seat/S3.md) stopped before play.

### [What did A know?](seat/J11.md) · observer replay

[Download the timing example](https://raw.githubusercontent.com/mpoliks/agentworld/ws/H6-world-lab/docs/world-lab/seat/J11.html). At step 3, compare the collector’s last reading with the stock the observer sees. Change the order to try a hypothetical interruption. Invented arithmetic only.

### [One seat, three histories](seat/J6.md) · offline timeline

Compare a wait, a scripted handoff and a direct copy of the same actions. Four days of a synthetic fixture. No human or model decisions.

### Participant build · scripted checks only

| Check | What passed | What remains |
| --- | --- | --- |
| [J6 replay](seat/J6.md) | Matched actions reproduced the same physical state under different controllers. | Browser layout and keyboard review |
| [J7 permission](seat/J7.md) and [J8 preview](seat/J8.md) | Refusal, revocation and stale forms prevented delivery to the mock. | Participant authentication and usability |
| [J9 settlement](seat/J9.md) | One synthetic day settled. Failed decisions and audit failure left the world unchanged. | Connect to durable recovery |
| [J10 interruption](seat/J10.md) | Four process exits and refusal passed. Unresolved and answered days remained distinct. | No automatic continuation or live recovery |

No participant data or model calls entered these checks. A local mock supplied one neighbor's decision. No live session changed.

### Play the original Sandbox

[Local rehearsal and setup](seat/README.md) · [Seven-day build](seat/PLAN.md) · [Full development roadmap](ROADMAP.md)

One participant seat and seven scripted neighbors. Local observations, three actions per day and history review. The Atlas and both prior replays are accessible from the player page.

### What changes over 100,000 turns?

[Long-run findings](continuity/LONG_RUN.md) · [256 paired histories](continuity/README.md) · [Why we retired Inlet](inlet/READOUT.md) · [Research questions](NEXT.md)

| Material service under full support vs private saving | Turn 64 | Turn 100,000 |
| --- | ---: | ---: |
| Independent harvests, free delivery | +9.521 pp | +9.375 pp |
| Correlated harvests, free delivery | +1.804 pp | +1.758 pp |
| Larger stores, costly delivery | +0.084 pp | −0.113 pp |

Exact expected cumulative differences under imposed policies. In the last case, starting wealth moves the reversal from turn 112 to 171.

[Hourly log](#hourly-log)  ·  [Research plan](PLAN.md)  ·  [A1 measurements](A1.txt)  ·  [Code](expedition.py)  ·  [Project context](../plans/handover.md)

### Explore the study

**[Download the interactive Observatory and World](https://raw.githubusercontent.com/mpoliks/agentworld/ws/H6-world-lab/docs/world-lab/index.html)** · [Source](shell.html) · [Architecture and validation](ARCHITECTURE.md)

Save as `index.html` and open in a browser. GitHub may show the HTML source. The offline snapshot covers A1. Hourly updates appear here.

| View | Available now | Planned |
| --- | --- | --- |
| Observatory | Compare 128 history means, uncertainty, settlements and weather controls | Production, survival, wealth, authority and claim transfers |
| The World | Inspect 64 pairs per history through three reconstructed phases | Geographic replay, trade links and reviewed dialogue |
| Genesis / Inheritance | Design only | Matched comparisons under shared physical laws |

![A1 results. Splitting returns gains 0.279 units each. A gift gains the crew 1.567 and costs the outfitter 1.008.](board.svg)

### Scripted studies · no LLM decisions

**[Self-finance and the limits of delegation](RESULTS.md)** · [Frozen tests](A2.md) · [Full table](screen.txt) · [Comprehension protocol](M0.md)

When sailing succeeds 85% of the time and tomorrow counts at 90%, both sides gain from equal sharing only if the route has less than a 26.88% chance of remaining open tomorrow and repayment is credible. Delegation beats renewed permission in three of nine cases but always ties a local automatic rule by construction. Both comparisons are exploratory.

### Earlier A1 screen

Both arrangements produced the same cargo given identical departures. Sharing made participation worthwhile on average for both parties. The crew was scripted to repay. We have no evidence yet that they would choose to do so.

| Study | Question | Evidence |
| --- | --- | --- |
| 🟢 Archipelago | Can both sides benefit from an advance? | A2 isolates the option to save |
| 🟡 Computational commons | Does pooling protect continuity? | Design |
| 🟡 Inherited workshops | When does delegated authority pay? | D1 analytic bound |
| 🟡 Model decisions | What does a change of controller preserve? | [S6 complete](seat/S6-status.md) · [Debt succession proposed](seat/J5.md) |

<details><summary><b>A1 · Inspect the numbers and the negative control</b></summary>

| Compared with working ashore | Mean | Approx. 95% interval |
|---|---:|---:|
| Physical units per pair | +0.559 | +0.525 to +0.592 |
| Each party under equal sharing | +0.279 | +0.263 to +0.296 |
| Pairs worse off under sharing | 7.49% | 6.95% to 8.04% |
| Joint change in all-rough weather | 0 | 0 to 0 |

Each history contains 64 pair observations. Intervals use 128 history means. The exact expected joint gain is 0.5 × (0.85 × 6 − 4) = 0.55. No voyage is attempted in the all-rough control. The gift is a forced comparison and its supplier would prefer working ashore.

Run `python3 expedition.py` in this directory and compare stdout with [A1.txt](A1.txt). [Frozen plan](https://github.com/mpoliks/agentworld/commit/9f9be46cc8a60e633d99aa8a8d33f2cce9060765).

</details>

## Hourly log

Times are UTC. Each entry is a snapshot. Refresh this page for the latest published checkpoint.

| Time | Change | Next |
| --- | --- | --- |
| 2026-12-29 09:44 | [OPEN1](seat/OPEN1-results.md), [CAL1](seat/CAL1.md), tool controls and four gate stops. No new upstream feedback. | Compare own receipts with native views. |
| 2026-12-29 08:44 | [R22](seat/R22.md) and [J45–49](seat/J49.md) verified. No new upstream feedback. | Check [S11](seat/S11.md) against native settlement offline. |
| 2026-12-29 07:44 | [J42–44](seat/J44.md) and [R18–20](seat/R20.md) published. Upstream and review checks unchanged. | Test a one-payment cap at matched positions. |
| 2026-12-29 06:44 | [S10 arrival](seat/S10-access.md), [R15–17](seat/R17.md) and [J41](seat/J41.md) published. Upstream and review checks unchanged. | Test stale and crossed reviews. |
| 2026-12-29 05:44 | [S7–9](seat/S9.md) separated memory display from harvest. [J38–40](seat/J40.md) verified offline packaging. No new upstream feedback. | Inspect stock on arrival in [S10](seat/S10.md). |
| 2026-12-29 04:44 | [R12–14](seat/R14.md) isolated horizon sensitivity. [J34–37](seat/J37.md) verified speech and clean export. Upstream and review check unchanged. | Test exported participant routes in isolation. |
| 2026-12-29 03:44 | [R7–R11](seat/R11.md) tested liquidity, timing, mobility and renewable supply. | Check storage losses after collection stops. |
| 2026-12-29 02:44 | [J28–30](seat/J30.md) added transfers, local replay and a hypothetical collector. [J31–32](seat/J32.md) checked ordered starting conditions. | Verify seven decisions with fresh approval each day. |
| 2026-12-29 01:44 | [J22–23](seat/J23.md) separated depletion from repeated costs. [J24–26](seat/J26.md) added a second decision and separated participant information. | Map the cached local observation. |
| 2026-12-29 00:44 | [J16–20](seat/J20.md) integrated two openings, local harvests, settlement and a matched controller comparison. | Trace the costs and competing harvests behind the [waiting comparison](seat/J21.md). |
| 2026-12-28 23:44 | [R6](seat/R6.md) closed with no viable one-day payment. [J12](seat/J12.md)–[J14](seat/J14.md) separated assent, delivery and receipt visibility. | Show the observation timing alongside the physical transfer in an offline replay. |
| 2026-12-28 22:44 | [R1](seat/R1.md)–[R4](seat/R4.md) measured the cost of restraint. [R5](seat/R5.md) identified uninterrupted turns as an assumption. [J10](seat/J10.md) passed synthetic restart checks. | Show what a collector could see before acting, alongside the full observer record. |
| 2026-12-28 21:44 | [S6 access](seat/S6-access.md) separated relocation from local preservation. [J6 timeline](seat/J6.md) and [J7](seat/J7.md)–[J9](seat/J9.md) synthetic checks passed. | Distinguish unanswered requests from answers awaiting settlement after restart. |
| 2026-12-28 20:44 | [S6 reconciliation](seat/S6-balance.md) separates recovery from final stock. [J3](seat/J3.md), [J4](seat/J4.md) and [J5](seat/J5.md) passed synthetic checks. Upstream 4ce6a65 adds inherited mornings. | Inspect site depletion and competing access at handback. Browser review pending. |
| 2026-12-28 19:44 | [J2 recovery](seat/J2.md) passed. [S5 corrected](seat/S5-status.md). [S6](seat/S6-status.md) completed its rehearsal with temporary model control and scripted return. | Inspect eight matched maps. |
| 2026-12-28 18:42 | S3 passed. Two model seats moved and recorded memories. Paired histories launched. | Inspect completion and weather divergence. |
| 2026-12-28 18:29 | Sandbox seat passed browser rehearsal. Scripted players extinct by day 252 on one map. | Verify decision handoff and replay before mixed play. |
| 2026-12-28 18:18 | C1 and C2 found a delayed reversal. Inlet retired for long-term lending. Both model checks preserved. | Test switching and repeated support. |
| 2026-12-28 18:12 | M0 comprehension only. Two accepted responses, third truncated, fourth unasked. | Separate response format from arithmetic before a fresh screen. |
| 2026-12-28 17:54 | A2 and D1 reproduced. No independent firm advantage identified. | Test unforeseen tasks with revisable rules. |
| 2026-12-28 17:43 | Linked the A1 comparison and schematic replay. Verified every reconstructed history. No new study outcomes. | Test saving and default. |
| 2026-12-28 17:36 | A1 reproduced the analytic expectation within uncertainty. Identical total cargo under the matched gift weakens a credit-specific explanation. | Test saving, default and alternative settlements. |
