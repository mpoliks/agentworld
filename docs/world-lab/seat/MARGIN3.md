# MARGIN3 · Does displaying the subtraction change work?

Exploratory plan, 29 December 2026. A fresh five-morning Sandbox history. Compare the same final choice under three displays crossed with two schema orders. This addresses a possible obstacle to interpreting bargaining. If an inhabitant keeps working even when a visible stock cannot pay for the action, refusal to buy help is weak evidence that the help has no value.

Use THIRD's model and request settings, full morning view, three sequential actions, energy rules and first two receipts. No participant inputs. One DeepSeek V4.1 Flash 1214 controller on Relace FP8 with reasoning off, temperature zero. First require a real harvest within two single decisions from (6,2) with the only site at (5,4), 4.00 there, passive neighbor, seed 59621. No refused action, stop if unreachable after one, no profitability criterion. No play after any failure. No retries. At most 42 calls including practice.

Seed 59622. Both start with 9 at (3,4). The site there has 2.75, another at (5,4) has 1.85. Stocks set the cap and base flow under native weather. The scripted neighbor gathers on slot one on days 2, 3 and 5, otherwise waits. The hosted seat acts freely in all three slots. Fork after slot two. Use only its own latest successful harvest receipt to derive a displayed bound. No hidden stock, next yield, neighbor action or recommendation. If slot two was not a successful gather, leave all displays raw and count the morning as unexposed.

* R retains the raw history. F appends the reported stock and gathering energy cost side by side. N appends the same line plus the signed maximum energy change from that stock less the fee. State that this is an upper bound, since extraction may fall short. A positive bound cannot guarantee a profit.
* Lowercase r,f,n swap wait and gather in the structured response schema. No other change. These are schema variants. We cannot assume the provider exposes this ordering in the model's text.
* Request orders RfNrFn, FnRfNr, NrFnRf, rFnRfN, fNrFnR. Only R continues every morning, including if another arm performs better. Matched native gather and wait at the same prefix give the realized draw margin. Stop on sleep, request error or invalid response. Preserve all partials.

Primary contrast is N minus F in closing energy by morning, averaged over the two orders then summed. Also report F minus R, each order separately, gather frequencies, costly draws and missed profitable draws relative to waiting. Inspect non-gather acts, neighbor outcomes, refusals and stock reports. Verify that appending the subtraction alone does not change mechanical settlement with fixed actions. Include synthetic always-work and always-wait controls. Verify both profitable and losing states and both schema orders before any hosted requests.

If every display retains both good and bad draws, the simple rule of always gathering remains sufficient to reproduce observed final choices. If all work stops under N, it may just discourage action. Selective stopping at losses would motivate replication. No test of intent, cross-day learning, profitability of bargaining or population effects. All forks share one mixed physical history with raw presentation on the continuing path.

## Completed · 42 hosted decisions, one five-morning path

Plan 2a93ba3, [code](margin3.py) 0e728d9. Practice passed by moving to (5,4) and harvesting. Synthetic workers and waiters produced identical physical outcomes across displays for identical actions. Both opportunities were verified against native waiting. All six final requests per morning were reviewed. Swapping the two schema entries back restored byte-equivalent request content after JSON parsing.

**Showing the subtraction changed where the controller went.** On each losing morning it moved to the other site under the signed bound, in both schema orders. Under both raw and fee-only displays it kept harvesting. On both profitable mornings the signed display preserved harvesting. Thus a fixed always-gather rule no longer reproduces the choices.

| Morning | Reported stock | Gather vs wait | Raw | Fee | Signed bound | Raw close | Neighbor close |
|---|---:|---:|---|---|---|---:|---:|
| 1 | 0.91 | +0.62 | G/G | G/W | G/G | 10.06 | 8.00 |
| 2 | 0.09 | −0.11 | G/G | G/G | M/M | 10.33 | 7.68 |
| 3 | 0.09 | −0.11 | G/G | G/G | M/M | 10.60 | 7.36 |
| 4 | 0.91 | +0.62 | G/G | G/G | G/G | 11.66 | 6.36 |
| 5 | 0.09 | −0.11 | G/G | G/G | M/M | 11.93 | 6.04 |

G gathered, W waited, M moved to (5,4). Each pair gives ordinary then swapped schema. All ten shared choices gathered. No refusals. The neighbor closed identically across forks. The fee-only wait missed 0.62 once. Single completions cannot distinguish ordering from output variability.

**The primary immediate energy result is +0.16 for signed minus fee**, averaging the two orders then summing mornings. Ordinary order gave −0.15 and swapped gave +0.47. Fee minus raw was 0.00 and −0.62 respectively, averaging −0.31. Signed minus raw was −0.15 under each order. The primary positive sign depends entirely on the one missed gain in the fee comparison.

Moving cost 0.16, more than the 0.11 lost by gathering and more than waiting. Each move therefore reduced immediate energy by another 0.05 relative to raw. It also changed tomorrow's starting position. Those branches never continued. We cannot infer whether this was a useful investment, a reaction to a minus sign or a different heuristic. The signed display also added cautionary wording. Separate wording from arithmetic and follow the destination before interpreting welfare.

The five mornings share one history. Repeated forks are not independent replications. The finding concerns a response to an interface. No negotiation was offered. In future bargaining studies report whether participants respond to the material terms of their own alternatives before inferring a preference for independence.

Session checks at 11:06 UTC showed only this branch advancing and no new feedback from Marek.
