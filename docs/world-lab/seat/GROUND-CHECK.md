# Shared Ground · Before interpreting the five checks

Static review of [3f9941a](https://github.com/mpoliks/agentworld/commit/3f9941a). No check outputs inspected, no maps played. These are possible failures of identification. Their size is unknown.

**First fix the lender's outside option.** In [shared_check.py lines 87–118](https://github.com/mpoliks/agentworld/blob/3f9941a/scripts/swarm/native/shared_check.py#L87-L118) the solar lender creates a dictionary entry for the site before arriving there. The next call sees a nonempty dictionary and returns to gathering even if the machine is still absent. A lender travelling to the site can therefore abandon it after one day. Even on site the solar lender stops after one build attempt. The independent well lender normally stops adding body once any mass is present (salt trips can allow further builds). An advancing lender can build repeatedly.

At two work units per day, without building aids, even fully practised hands fit at most 24 of the 60 saved units on the first day. With unused hands the limit is 14.4. This can make a loan look attractive by preventing the same capital from working elsewhere. Allow all three policies to keep trying until the same earmarked budget is deployed or time runs out. Cap each contribution to the remaining principal. Report actual quantities built, stranded capital, work and output by map, role and option.

**Rule 3 does not require full repayment.** [Collection](https://github.com/mpoliks/agentworld/blob/3f9941a/scripts/swarm/native/shared_check.py#L126-L136) requires strictly more than five energy. A final balance of five or less can remain indefinitely. Debt is reduced without checking whether the take succeeded. The score ignores outstanding balances. It also averages three positions separately for lender and borrower before checking both signs. For example, crew gains (4, −1, −1) and lender gains (−1, 4, −1) each average positive with no mutually profitable pair. This is arithmetic, not a result from a map. Preserve the published score. Show successful receipt, remaining debt in cents and both gains for the **same** position beside it. The prescribed conversion is a valuation assumption, not a market price.

**Other interpretation limits.** Rule 1 compares 50 surface agents to the 26 left after assigning drillers. Also compare those same 26 in both arms. Rules 1 and 4 use rounded summaries for decisions. Show unrounded values too. Rules 2 and 5 split gross machine harvest equally among attributed owners even when energy remains in a store. Report delivery and maintenance separately. Solar losing to a crew does not establish that solo solar cannot cover upkeep. The crew also sees pooled sites and current stocks beyond ordinary sight. Match that information across benchmarks or label the advantage.

## Compatibility with the frozen continuity measure

[Shared and Apart](https://github.com/mpoliks/agentworld/blob/3f9941a/scripts/swarm/native/shared.py) share weaker sun and wind, reduced salt requirements and retrospective writing instructions. The comparison jointly changes regional pooling and the link to spring recharge. It cannot separate those effects. A positive deep gather is recorded as delivered output before the operating draw. The new stores event can follow a morning snapshot, so validate the closing morning by date.

**Metering gap.** A distant wire withdrawal in [anything.py](https://github.com/mpoliks/agentworld/blob/3f9941a/scripts/swarm/native/anything.py#L408-L429) logs the requested quantity even though the source can supply less and transmission loses energy. Record requested, actually debited and actually received units separately outside the world log. For a wire deposit use delivered plus loss as the sender's expense. If a necessary transfer cannot be resolved, follow [the freeze](GROUND.md) and withhold the ambiguous score. No change to the primary measure.

For comparison players, the current loop directly reads world stock and group state. The [local policies](GROUND-EXCHANGE.md) need a separate observation and receipt adapter. They cannot be treated as an equivalent arm simply by replacing the work function.

## Revision 5415c26 · Scripted simulations — no LLM decisions

[Published summary](https://github.com/mpoliks/agentworld/blob/5415c26/outputs/native/shared_check.json) · [Revision history](https://github.com/mpoliks/agentworld/blob/5415c26/docs/plans/shared_ground.md). The first check failed two rules. The second passed before a small-machine depletion correction. The third reports five passes on fresh maps 933–948. These are aggregate upstream results. No maps rerun here.

The credit comparison now covers five positions and limits each collection to half the store. It still compares separately averaged gains, leaves the five-unit cutoff and uses the same restricted alternative investments. The published 13/16 therefore measures joint positivity of two map averages. It does not disclose how many actual lender–crew pairs both gained after full payment. Retain the five reported decisions and publish the unrounded matched records before interpreting credit.

The reported awake fraction falls from 97% with surface gathering to 77% with intensive drilling. That is a comparison of scripted regimes, including changes in work allocation. It cannot isolate depletion or show that an individual would start drilling.

## Fourth check · Protocol change before results

[930dc1b](https://github.com/mpoliks/agentworld/commit/930dc1b) withdraws the third check's credit pass. The revised code allows continued investment, credits actual balance changes, allows small final payments, compares the same surface cohort, scores before rounding and logs wire losses. These changes supersede the corresponding concerns above for new runs only.

Keep original rule 3 separate from 3b. The latter doubles the energy promised per unit of matter from two to four. It was chosen using practice maps. On fresh maps 949–964 the plan requires 3b and rules 1, 2, 4, 5 and 6. Original rule 3 is reported but no longer blocks play. Rule 6 tests first and last drilling incentives at crew level. Neither a positive average nor a unilateral crew gain establishes individual consent.

The revised script counts joint pair gains and full settlement separately. If B of N pairs gain together and P are fully paid, the number meeting both conditions lies between max(0, B + P − N) and min(B, P). Without exact positive principal, zero outstanding debt can also mean no advance. Report actual initial delivery, both gains and settlement in one row per position before interpreting the intersection. Five positions on one map are dependent.

## Fourth check · Scripted simulations — no LLM decisions

[Published aggregates](https://github.com/mpoliks/agentworld/blob/84e475d/outputs/native/shared_check.json) · [Decision rules before the fourth check](https://github.com/mpoliks/agentworld/blob/930dc1b/docs/plans/shared_ground.md). The engine and scoring script did not change between these commits. We checked the aggregate arithmetic without replaying any maps. The 80 positions are nested within 16 maps.

**The higher price moves the bottleneck from lender to borrower.** The original 20% premium failed on the fresh maps (7/16 positive for both map averages). The alternative payment of four energy per matter met the amended threshold exactly (12/16). This supports investigating a feasible price. It leaves open whether participants would choose that price or agree on the same partner.

| Payment per matter | Both gain | Crew alone gains | Lender alone gains | Neither gains | Zero balance | Both gain and zero balance |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 energy | 33 | 31 | 7 | 9 | 76 | 29–33 |
| 4 energy | 44 | 1 | 30 | 5 | 73 | 37–44 |

Subtract joint wins from each marginal win count to recover the two exclusive categories. The intersection bounds above imply at least four more jointly positive, zero-balance positions at the higher price. They do not identify which positions changed, whether all principal was deployed, or whether the improved terms would survive refusal. At the higher price 30 of 74 lender wins have no corresponding crew win. An offer chosen by a lender alone is a poor proxy for a deal.

Both the first and last drilling comparisons favour drilling on 16/16 maps. Yet average awake-days fall from 99.3 without drilling to 95.8 with all crews drilling. End-of-run wakefulness falls from 98% to 87%. A private production incentive can coexist with lower collective survival. The measures differ, so this alone does not establish a social dilemma under a common payoff. The open comparison is still a proprietor purchasing inputs versus an enduring crew.

**Disposition.** Retain rule 3 as failed. Use 3b as a feasibility screen only. The fourth check clears the amended scripted criteria. It says nothing about spontaneous borrowing or organization by models.
