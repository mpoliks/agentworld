# What can two receipts teach?

29 December 2026 · Analytical audit of [RIPPLE](RIPPLE.md). No new observations.

In the unassisted energy-only Sandbox, a successful gather reports gross yield and stock remaining **at execution**. Their sum recovers stock immediately before that gather. Between two such receipts on the same tile in one day, the first remainder minus the second reconstructed starting stock gives intervening depletion. It cannot identify a rival's intention. Across nights, regrowth invalidates that subtraction. See [do_gather and end_day](../../../scripts/swarm/native/sandbox.py).

## A bound the controller can use without the yield formula

If the last reported remainder is r and the next gather costs 0.20, its direct net return lies between −0.20 and min(r, 3.00) − 0.20 before replenishment. Assume the agent can pay, has work left and stays on that energy site. Another gatherer can reduce the upper bound. Below 0.20 a further harvest must lose energy. At exactly 0.20 it can at best break even. This says nothing about a willingness to deny resources to someone else.

At 1.80 the first receipt gives 0.88 and leaves 0.92. A second unopposed gather gives 0.82 and leaves 0.10. Now the third gather loses at least 0.10. The first receipt alone did not establish that loss. [RIPPLE](ripple.py) locked both remaining actions before anyone could see the second receipt.

## Two receipts still leave a strategic uncertainty

At 2.30, unassisted gathers return 0.92 then 0.85, leaving 0.53. A neighbor who waits until after that second receipt can take all 0.53 before the third decision executes. An idle neighbor leaves it untouched. The focal agent has identical own receipts either way. Even knowing the exact formula, a final gather earns +0.33 or −0.20. Under these two possibilities its expected immediate gain is positive only if the probability of finding the stock intact exceeds 20/53. This is a threshold, not an estimated probability.

## Measurement implication

Hold the first two actions, both agents' prior observations, priority and weather fixed. Fork only disclosure of the second receipt before the final choice. Keep the same number of decisions and suppress updated balances in the blind fork. Give both arms the first receipt. Track certain-loss attempts separately from uncertain contests and from command refusals. Count eligible prefixes and report zero exposure if none occur. Avoiding a known loss can demonstrate use of a bound. Learning a production rule across days requires additional evidence, including a way to retain experience. Reuse a saved morning view because the native view consumes news and mail.
