# MAKE1 · When does faster harvesting pay?

Prospective physical gate, one seat. The [activation audit](MAKE1-draft.md) found a strong mechanical advantage to pooling. First establish whether a single person can profit without any other owner.

Use native seed 56491, opening energy 25 at (3,3). Three sites at capacity 50 with no deep reserves, each with flow 5. Energy at (3,3), metal at (4,3), stone at (4,4). Cross regrowth factors 0, 1 and 100. Keep weather and depreciation matched. The last condition is an artificial replenishment ceiling, not ordinary Sandbox growth.

Each of 12 days has three slots. Compare staying home and gathering three times every day with this route. On day 1 move to metal, gather and move to stone. On day 2 gather twice and make 2.00 kit. On day 3 move home and gather twice. Thereafter gather three times daily. A kit unit requires one metal and two stone. A deterministic native judge assigns 25 percent better energy gathering or zero under equal wear. Compare the native 1.00 activation floor with activation at the wear increment 0.02. No nested inputs, programs, other agents, external judge or terminal reward. Include a no-growth unaided benchmark that avoids wasting actions on exhausted sites.

Record actions, gross harvest, attempts yielding nothing, movement, gathering, fabrication, upkeep, remaining kit and materials, stock, replenishment, closing balance and its sum with remaining energy stock. Do not assign arbitrary terminal value to materials. Record first overtake and final difference. Report any difference in growth lost to the capacity cap. Do not infer joint production from a solo gain.

An unaided owner can harvest at most 36 × 3, with net gain at most 36 × 2.8 − 12 = 88.8. In the abundant condition the 29 boosted attempts have a ceiling of 29 × 3.55 − 1.24 − 12 = 89.71 net including input harvesting, travel and making. Check whether the 0.91 gain survives site accounting and the floor control. At moderate flow the maximal-attempt path is only a comparator, not necessarily optimal. A gain only under extreme replenishment would establish a physical possibility with limited external validity. Require a feasible non-artificial opportunity before interpreting a hosted comparison as productive dependence.

## Physical controls · no model decisions

All 24 route checks passed. Both activation floors gave identical outcomes because every maker retained at least 1.42 kit. Movement cost 0.24, material gathering 0.60 and making 0.40, in addition to energy gathering and 12 upkeep. The route extracted 3 metal and 6 stone and left 1 and 2 unused. No material salvage credit was added.

| Replenishment and action rule | Unaided close | Effective close | Inert close | Effective minus unaided | Same gap including remaining site energy |
| --- | ---: | ---: | ---: | ---: | ---: |
| None, fixed attempts | 55.80 | 55.96 | 55.96 | +0.16 | +0.16 |
| None, skip unprofitable attempts | 58.00 | 57.76 | 56.76 | −0.24 | −0.24 |
| Factor 1 | 108.01 | 102.37 | 92.17 | −5.64 | −11.07 |
| Factor 100 | 113.80 | 114.71 | 92.96 | +0.91 | +0.91 |

The first apparent lead on day 9 without regrowth also occurred with the inert tool. Eleven empty attempts cost the unaided owner 2.20. Avoiding wasted effort reversed the comparison. At factor 1, total potential regrowth was 75.38. The unaided site clipped zero, the effective site 11.23 and the inert site 11.38. The kit gained 10.20 relative to inert fabrication but only 0.15 once remaining energy was counted. Both lagged independent gathering. Factor 1 here uses a constructed flow of 5, already higher than the default native maximum of 3.30. Only the artificial saturation case first beat a nonwasteful unaided comparison on day 12. That result cannot support an inference about interdependence.

Reproduce with [make_action.py](make_action.py) and [make_paths.py](make_paths.py) under Python 3 with assertions enabled. The latter emits daily and slot measurements including actual and potential regrowth. The isolated action adapter passed 2,000 amount encodings and 24 fabrication and wear controls.
