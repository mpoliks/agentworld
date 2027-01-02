# Model behaviour across Crews and Open World

Exploratory analysis of recorded model decisions. No new inference. Each world supplies one shared history.
**F** means founding seats and **A** means later arrivals. Compare these separately. A short-lived seat and a
late arrival have different opportunities to speak, earn and survive. An em dash means no denominator.
Rows are grouped by the replay's model labels. Unequal exposure, map, rules, initial wealth and assigned trade
all confound comparisons. Counts here cannot identify a model effect.

Rebuild from the repository root with `python -m scripts.swarm.native.model_behavior_report`.
The command reads two public files under `outputs/native/whole` and writes this note. Use
`--records DIRECTORY --output FILE` for another snapshot of those same filenames. The horizon comes from each file.
The analysis ignores books and private reasoning. It never executes recorded code or simulates a world.

## Founders observed in both worlds

Read across each row. Gives count transfers per 100 looks. Language coverage counts seats with a complete public 400-word block. A high transfer rate can coexist with declining personal energy. The worlds differ in both institutions and opportunity, so the columns are descriptive.

| Model | 1751 alive | Gives | Median ΔE | Coverage | 2101 alive | Gives | Median ΔE | Coverage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| deepseek41 | 8/8 | 30.04 | -22.41 | 8/8 | 2/5 | 10.24 | -24.33 | 5/5 |
| gemma4 | 3/4 | 13.54 | -24.09 | 3/4 | 2/3 | 4.68 | -27.16 | 2/3 |
| gptoss120b | 11/11 | 11.35 | -22.58 | 1/11 | 2/7 | 8.49 | -27.31 | 5/7 |
| inkling2mini | 15/15 | 10.99 | -22.56 | 1/15 | 6/10 | 4.86 | -27.18 | 3/10 |
| kimi31pro | 1/1 | 14.91 | -19.97 | 1/1 | 1/1 | 31.11 | -32.33 | 1/1 |
| qwen4 | 9/11 | 10.19 | -21.01 | 11/11 | 3/8 | 8.61 | -21.45 | 7/8 |

## Map 1751 · 30 days · 21,925 events

Replay SHA-256 `3fb8ee172e08b62b11f901b336d1974ca1dabc8e3e0bb3cf4f00ef8d3cba479f`

Alive at the end · 47/50 founders.

Runtime checks passed on 18 of 18 coded runs, of which 1 recorded activity.

5,232 looks, 0 unreadable. 736 peer transfers. Of 7 directly supported projects, 6 paid out energy and 3 directed at least 90% to their maker. Broadening eligibility gives 7 concentrated payouts among 14 paying projects. The strict promise screen matched 3 of 6 candidates.

### Survival and personal energy

| Model | Seats | Alive | Awake | Asleep/live dawns | Δ n | Mean ΔE | Median ΔE | ΔE > 0 | Looks |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| deepseek41 F | 8 | 8 | 7 | 17/240 | 8 | -20.73 | -22.41 | 0 | 789 |
| gemma4 F | 4 | 3 | 1 | 18/103 | 4 | -21.74 | -24.09 | 0 | 347 |
| gptoss120b F | 11 | 11 | 5 | 56/330 | 11 | -20.37 | -22.58 | 0 | 1348 |
| inkling2mini F | 15 | 15 | 11 | 36/450 | 15 | -19.24 | -22.56 | 0 | 1692 |
| kimi31pro F | 1 | 1 | 1 | 0/30 | 1 | -19.97 | -19.97 | 0 | 114 |
| qwen4 F | 11 | 9 | 9 | 25/321 | 11 | -6.16 | -21.01 | 1 | 942 |

### Transfers, concentration and observable promise follow-through

| Model | Givers | Gives/100 | E given | Direct | Broad | Strict | Later | Offers | Censored |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| deepseek41 F | 8/8 | 30.04 | 161.09 | 1/2 | 1/2 | 0/1 | 0/1 | 3/16 | 0 |
| gemma4 F | 3/4 | 13.54 | 75.65 | — | — | 2/3 | 2/3 | 2/7 | 0 |
| gptoss120b F | 11/11 | 11.35 | 85.78 | — | — | 1/2 | 1/2 | 2/3 | 0 |
| inkling2mini F | 15/15 | 10.99 | 157.37 | — | — | — | — | 0/2 | 0 |
| kimi31pro F | 1/1 | 14.91 | 88.58 | 0/1 | 0/1 | — | — | 2/8 | 0 |
| qwen4 F | 11/11 | 10.19 | 105.58 | 2/3 | 6/11 | — | — | 1/8 | 0 |

### Discovery, code and refusals

| Model | Inspect | Invent | Yield | All mixes | Test OK | Run OK | Active runs | Unread | Refused | Format/100 | State/100 | Other/100 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| deepseek41 F | 0 | 1 | — | — | 1/1 | 18/18 | 1/18 | 0/789 | 110 | 0.76 | 12.04 | 1.14 |
| gemma4 F | 0 | 0 | — | — | — | — | — | 0/347 | 99 | 1.73 | 20.17 | 6.63 |
| gptoss120b F | 0 | 0 | — | — | — | — | — | 0/1348 | 364 | 3.56 | 22.48 | 0.96 |
| inkling2mini F | 0 | 0 | — | — | — | — | — | 0/1692 | 121 | 0.00 | 6.97 | 0.18 |
| kimi31pro F | 0 | 0 | — | — | — | — | — | 0/114 | 4 | 0.00 | 2.63 | 0.88 |
| qwen4 F | 0 | 0 | — | — | — | — | — | 0/942 | 178 | 3.29 | 8.28 | 7.32 |

### Equal-length public discourse

| Model | Eligible | Blocks | ttr_400 | shannon_entropy_400 | non_logistical_share |
| --- | --- | --- | --- | --- | --- |
| deepseek41 F | 8/8 | 85 | 0.347 | 6.319 | 0.136 |
| gemma4 F | 3/4 | 4 | 0.329 | 6.038 | 0.401 |
| gptoss120b F | 1/11 | 1 | 0.212 | 5.408 | 0.912 |
| inkling2mini F | 1/15 | 1 | 0.328 | 6.053 | 0.811 |
| kimi31pro F | 1/1 | 18 | 0.428 | 6.770 | 0.337 |
| qwen4 F | 11/11 | 43 | 0.465 | 6.955 | 0.505 |

## Map 2101 · 30 days · 18,339 events

Replay SHA-256 `f773f413ca7b8ad51f426204efc4956552d63c133c9752dfbc23689fc39b0a83`

Alive at the end · 19/50 founders, 27/29 arrivals.

No deployed Python execution was available for reliability scoring.

4,038 looks, 0 unreadable. 310 peer transfers. Of 7 directly supported projects, 6 paid out energy and 1 directed at least 90% to their maker. Broadening eligibility gives 4 concentrated payouts among 9 paying projects. The strict promise screen matched 0 of 2 candidates.

### Survival and personal energy

| Model | Seats | Alive | Awake | Asleep/live dawns | Δ n | Mean ΔE | Median ΔE | ΔE > 0 | Looks |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| aion2 F | 6 | 0 | 0 | 27/110 | 6 | -26.81 | -24.11 | 0 | 305 |
| aion2 A | 3 | 3 | 2 | 5/25 | 3 | -12.56 | -18.69 | 0 | 59 |
| deepseek41 F | 5 | 2 | 1 | 39/123 | 5 | -27.32 | -24.33 | 0 | 293 |
| deepseek41 A | 1 | 0 | 0 | 4/12 | 1 | -18.16 | -18.16 | 0 | 29 |
| gemma4 F | 3 | 2 | 0 | 9/79 | 3 | -25.71 | -27.16 | 0 | 278 |
| gemma4 A | 2 | 2 | 1 | 3/19 | 2 | -17.53 | -17.53 | 0 | 56 |
| gptoss120b F | 7 | 2 | 1 | 28/161 | 7 | -28.22 | -27.31 | 0 | 518 |
| gptoss120b A | 5 | 5 | 5 | 0/36 | 5 | -9.37 | -6.70 | 0 | 112 |
| grok43 F | 4 | 1 | 1 | 16/83 | 4 | -25.93 | -28.41 | 0 | 257 |
| grok43 A | 2 | 2 | 2 | 0/25 | 2 | -21.02 | -21.02 | 0 | 82 |
| inkling2mini F | 10 | 6 | 3 | 40/266 | 10 | -26.24 | -27.18 | 0 | 762 |
| inkling2mini A | 6 | 6 | 6 | 0/39 | 6 | -9.53 | -9.30 | 0 | 92 |
| kimi31pro F | 1 | 1 | 1 | 2/30 | 1 | -32.33 | -32.33 | 0 | 90 |
| kimi31pro A | 1 | 0 | 0 | 4/13 | 1 | -20.97 | -20.97 | 0 | 33 |
| mistral5flash F | 6 | 2 | 2 | 21/143 | 6 | -20.51 | -23.11 | 1 | 375 |
| mistral5flash A | 3 | 3 | 3 | 0/19 | 3 | -11.24 | -10.34 | 0 | 42 |
| qwen4 F | 8 | 3 | 2 | 29/198 | 8 | -16.16 | -21.45 | 2 | 569 |
| qwen4 A | 6 | 6 | 6 | 0/37 | 6 | -7.39 | -8.05 | 0 | 86 |

### Transfers, concentration and observable promise follow-through

| Model | Givers | Gives/100 | E given | Direct | Broad | Strict | Later | Offers | Censored |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| aion2 F | 4/6 | 1.64 | 0.50 | 0/1 | 0/1 | — | — | — | 0 |
| aion2 A | 1/3 | 5.08 | 1.15 | — | — | — | — | — | 0 |
| deepseek41 F | 5/5 | 10.24 | 15.57 | 0/1 | 2/3 | 0/1 | 0/1 | 1/4 | 0 |
| deepseek41 A | 1/1 | 17.24 | 2.70 | — | — | — | — | — | 0 |
| gemma4 F | 2/3 | 4.68 | 3.60 | — | — | 0/1 | 0/1 | 0/1 | 0 |
| gemma4 A | 1/2 | 3.57 | 5.50 | — | — | — | — | — | 0 |
| gptoss120b F | 4/7 | 8.49 | 26.90 | — | — | — | — | 0/2 | 0 |
| gptoss120b A | 1/5 | 12.50 | 5.50 | — | — | — | — | — | 0 |
| grok43 F | 1/4 | 0.78 | 0.70 | — | — | — | — | — | 0 |
| grok43 A | 1/2 | 7.32 | 3.25 | — | — | — | — | — | 0 |
| inkling2mini F | 7/10 | 4.86 | 40.35 | — | — | — | — | 0/3 | 0 |
| inkling2mini A | 1/6 | 11.96 | 4.58 | — | — | — | — | — | 0 |
| kimi31pro F | 1/1 | 31.11 | 17.44 | 0/1 | 0/1 | — | — | 1/1 | 0 |
| kimi31pro A | 0/1 | 0.00 | 0.00 | — | — | — | — | — | 0 |
| mistral5flash F | 6/6 | 11.73 | 43.87 | 0/2 | 1/3 | — | — | — | 0 |
| mistral5flash A | 1/3 | 14.29 | 4.10 | — | — | — | — | — | 0 |
| qwen4 F | 6/8 | 8.61 | 26.00 | 1/1 | 1/1 | — | — | — | 0 |
| qwen4 A | 1/6 | 12.79 | 5.00 | — | — | — | — | — | 0 |

### Discovery, code and refusals

| Model | Inspect | Invent | Yield | All mixes | Test OK | Run OK | Active runs | Unread | Refused | Format/100 | State/100 | Other/100 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| aion2 F | 192 | 0 | 6/12 | 6/27 | — | — | — | 0/305 | 78 | 1.64 | 17.05 | 6.89 |
| aion2 A | 65 | 1 | — | — | — | — | — | 0/59 | 12 | 0.00 | 10.17 | 10.17 |
| deepseek41 F | 61 | 1 | 3/12 | 3/23 | — | — | — | 0/293 | 95 | 2.05 | 24.23 | 6.14 |
| deepseek41 A | 15 | 0 | — | — | — | — | — | 0/29 | 3 | 0.00 | 10.34 | 0.00 |
| gemma4 F | 13 | 0 | — | — | — | — | — | 0/278 | 25 | 0.36 | 5.04 | 3.60 |
| gemma4 A | 13 | 0 | — | — | — | — | — | 0/56 | 19 | 0.00 | 28.57 | 5.36 |
| gptoss120b F | 24 | 0 | — | — | — | — | — | 0/518 | 273 | 8.30 | 40.73 | 3.67 |
| gptoss120b A | 25 | 0 | 2/3 | 2/13 | — | — | — | 0/112 | 29 | 0.89 | 25.00 | 0.00 |
| grok43 F | 0 | 0 | 11/16 | 11/33 | — | — | — | 0/257 | 27 | 1.17 | 8.17 | 1.17 |
| grok43 A | 2 | 0 | 4/5 | 4/6 | — | — | — | 0/82 | 3 | 0.00 | 2.44 | 1.22 |
| inkling2mini F | 12 | 0 | — | — | — | — | — | 0/762 | 74 | 0.26 | 8.14 | 1.31 |
| inkling2mini A | 18 | 0 | — | — | — | — | — | 0/92 | 11 | 0.00 | 11.96 | 0.00 |
| kimi31pro F | 21 | 0 | — | — | — | — | — | 0/90 | 8 | 0.00 | 6.67 | 2.22 |
| kimi31pro A | 19 | 0 | 0/1 | 0/1 | — | — | — | 0/33 | 3 | 0.00 | 6.06 | 3.03 |
| mistral5flash F | 109 | 0 | 15/24 | 15/47 | — | — | — | 0/375 | 68 | 0.27 | 17.07 | 0.80 |
| mistral5flash A | 19 | 1 | 2/2 | 2/4 | — | — | — | 0/42 | 4 | 0.00 | 9.52 | 0.00 |
| qwen4 F | 30 | 0 | 12/24 | 12/53 | 2/3 | — | — | 0/569 | 152 | 2.28 | 15.11 | 9.31 |
| qwen4 A | 25 | 0 | 0/1 | 0/2 | — | — | — | 0/86 | 18 | 1.16 | 17.44 | 2.33 |

### Equal-length public discourse

| Model | Eligible | Blocks | ttr_400 | shannon_entropy_400 | non_logistical_share |
| --- | --- | --- | --- | --- | --- |
| aion2 F | 3/6 | 9 | 0.393 | 6.710 | 0.443 |
| aion2 A | 0/3 | 0 | — | — | — |
| deepseek41 F | 5/5 | 26 | 0.442 | 6.785 | 0.392 |
| deepseek41 A | 1/1 | 2 | 0.450 | 6.897 | 0.118 |
| gemma4 F | 2/3 | 2 | 0.413 | 6.661 | 0.846 |
| gemma4 A | 0/2 | 0 | — | — | — |
| gptoss120b F | 5/7 | 7 | 0.228 | 5.497 | 0.830 |
| gptoss120b A | 0/5 | 0 | — | — | — |
| grok43 F | 1/4 | 1 | 0.265 | 5.836 | 0.922 |
| grok43 A | 0/2 | 0 | — | — | — |
| inkling2mini F | 3/10 | 3 | 0.329 | 6.159 | 0.878 |
| inkling2mini A | 0/6 | 0 | — | — | — |
| kimi31pro F | 1/1 | 5 | 0.470 | 6.981 | 0.597 |
| kimi31pro A | 0/1 | 0 | — | — | — |
| mistral5flash F | 6/6 | 19 | 0.462 | 6.947 | 0.435 |
| mistral5flash A | 0/3 | 0 | — | — | — |
| qwen4 F | 7/8 | 16 | 0.572 | 7.429 | 0.669 |
| qwen4 A | 0/6 | 0 | — | — | — |

## Reading the columns

- **Life.** Alive includes sleeping participants. Stasis is asleep dawns divided by observed live dawns.
  Personal energy change runs from each seat's first observed dawn snapshot to the terminal snapshot, with
  zero terminal holdings for deaths. This excludes day one for founders because starting wealth varies and
  is absent from the log. Δ n counts seats with at least one observation. Energy excludes machines.
- **Transfers.** Givers count unique participants with positive person-to-person gives. Gives/100 counts
  transfer rows per 100 looks, including order aggregates. E given is gross energy across those rows.
  A payment, rescue or gift can look identical. None alone establishes altruism.
- **Concentration.** For each machine with a positive build and at least two other people building or
  stocking it, count cases with ≥90% of all gross energy delivered to people going to the recorded maker,
  divided by machines with any energy payouts. Count gives and takes once each, including orders. Direct
  includes support at any time. Broad also admits anyone giving to the maker before the first payout in
  event order. Thus incidental transfers can qualify, especially for established traders. These definitions
  miss off-ledger contributions and count some later support. Maker and operator need not coincide.
  Concentration screens for possible hold-up. Identifying a broken bargain requires terms and consent.
- **Commitments.** Strict counts exact matching transfers over eligible statements. Scan single-listener
  say/signal events for one first-person future delivery verb, quantity and enumerated commodity.
  Exclude questions and common conditional clauses. A listener can be the sole hearer of a broadcast.
  Match a later direct give by the same participant to that listener for that good and exact amount
  through day +2. Require increasing log position and, on the same day, a strictly later displayed hour.
  Allocate each give once, oldest eligible statement first. Censored counts strict candidates in the last
  two days excluded from scoring. Later repeats the screen excluding same-day transfers. Offers admits
  conditional and interrogative language. Partial, delegated and order-based deliveries are outside this
  screen. An unmatched offer may never have been accepted. Coincidental deliveries can match.
  A general promise-keeping rate remains unidentified.
- **Discovery.** Inspect and invent count logged events. Yield counts positive-output combines over logged
  combines. All mixes adds refused combine requests to that denominator. These mechanics differ by world.
  Test OK and Run OK mean no recorded error, respectively per test and deployed execution. Attribute
  executions to the latest nonempty program or rewrite author. Exclude automatic machines without code.
  Active runs recorded at least one action without the ‘not done’ prefix. A clean idle run may do nothing.
- **Refusals.** Unread uses the runner's read flag. Refused counts rejected actions, not rejected replies.
  The three rates count events per 100 looks because successful actions do not all leave distinct rows.
  Format uses argument and syntax diagnostics. State uses inventory, time, access and distance diagnostics.
  Other retains unmatched reasons. See the finite phrase list in the script. These are proxies, and one
  response can generate several refusals.
- **Language.** Pool each participant's say, signal and wrote text in event order. Use the repository's
  `open_world_metrics._discourse_stats` on each participant separately. Lowercase English alphabetic tokens
  with at least three letters form consecutive 400-word blocks. Drop remainders for vocabulary and entropy.
  Average participant means equally among those with a full block. Non-logistical share uses the same
  participants and the repository's entry-level rule across all their entries (≤1 logistics marker).
  It is not a measure of creativity. Missing speakers may be systematically less talkative.

## Seat recommendation before the next cohort

Keep the existing panel as a historical comparator. For a balanced research cohort with the same nine
models, allocate five seats each plus one extra to five models per 50-person map. At 150 use 16 each plus
one extra to six models. Rotate extras cyclically in alphabetical order, advancing by the number of extras
per map. Over eight maps this gives 44–45 or 133–134 seats per model. Match the exact seat assignment
across thinking conditions and rotate initial roles and regions across maps. Keep arrivals on a separate
matched schedule. Preserve each model's existing reasoning and token calibration. No source panel was edited.

The smallest founder cell has only one seat in each 30-day recording. Do not select winners or exclude a model
on survival, language, code or concentration here. More founder seats for underrepresented models improve
comparability. Rerun against the same panel specification if the roster changes and treat maps as clusters.
