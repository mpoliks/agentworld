# Can one payment cover several reports?

**Scripted calculations — no LLM decisions.** [Reproduce](bundle_value.py) with Python 3.12. This is a feasibility bound for specific strategies in [SIGNAL](SIGNAL.md). No participants or live sessions.

Give the collector and observer fresh two-day opportunities, each with 20 energy at home and 45 at one of two distant sites. Hold the opening positions fixed across opportunities and vary the rich location independently. Sum changes in closing energy without discounting. A short unsolicited message uses one command and 0.01 energy. A single transfer uses one command on the first morning of the first opportunity. Both decide before execution. No request, enforcement, return travel, storage of records or extra meeting is priced here. Those omissions favor bundling.

## When the observer would otherwise wait

A report increases expected collector energy by 0.57. The transfer displaces the third home harvest, costing 1.73 in addition to the amount paid. For n reports and one payment P the collector gains 0.57n − 1.73 − P and the observer gains P − 0.01n. Under these policies three reports cannot cover the loss. Four allow both sides to gain if 0.04 < P < 0.55. For example, paying 0.25 leaves the collector ahead by 0.30 and the observer by 0.21.

## When the observer can use the knowledge directly

Now the observer goes to the productive site immediately and gathers whenever possible, with or without sending the message. Compare the same two collector policies. Average both locations and all four combinations of execution priorities over the two days, with equal weights. These are enumerated cases, not independent samples.

| Per opportunity before payment | Collector gain | Observer loss | Joint change |
| --- | ---: | ---: | ---: |
| Otherwise waiting | 0.57 | 0.01 | +0.56 |
| Also gathering | 0.7875 | 2.5925 | −1.805 |

An initial estimate charged a full 2.80 lost harvest plus speech. Native checks rejected it. The two inhabitants now draw from the same stock, reducing later yields. Execution order matters too. In half the cases the observer leaves before the attempted payment, so the transfer fails while still occupying the slot. Even guaranteed delivery could not repair the negative joint change by redistribution. There is no profitable bundle length for this policy pair. Other trading and production strategies remain open.

## What this rules out

The four-report result assumes spare time, repeated proximity and follow-through. The native world does not reset positions or restore stocks for free. Upfront payment leaves an incentive to withhold later reports. Delaying payment leaves an incentive to default. This is no demonstration of spontaneous subscriptions, credit or synthetic final demand. Before hosted play seek a case where **both** parties can benefit while each has a credible independent use for their time. Count the cost of making contact and returning, and compare sharing information with using it oneself.
