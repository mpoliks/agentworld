# A2 and D1 · Scripted simulations — no LLM decisions

[Prospective screen](A2.md) at 98c9013. Run `python3 screen.py` and compare against [full output](screen.txt). Exploratory.

## A2 · What is the value of acting now?

Write p for voyage success, q for the chance the route remains open and d for discount. The crew can obtain B = max(2, d × (2 + q × (6p − 2))). The outfitter can obtain 2. A successful voyage paying the outfitter r leaves 6 − r to the crew. Both strictly gain when 2/p < r < 6 − B/p. This interval exists exactly when 6p > B + 2. Equal division also requires 3p > B. At d = 0.9 and p = 0.85 the two thresholds for q are 46.59% and 26.88%, respectively. At p = 0.35 no split works.

| Route persists | Expected joint discounted surplus | Physical difference if imposed, mean [95% interval] | Pairs losing physical output |
|---|---:|---:|---:|
| 0% | +1.1000 | +1.067 [1.038, 1.097] | 15.55% |
| 25% | +0.6025 | +0.303 [0.268, 0.337] | 36.58% |
| 50% | −0.0950 | −0.459 [−0.492, −0.426] | 57.46% |
| 100% | −1.4900 | −2.000 [−2.000, −2.000] | 100% |

Intervals use 256 history means. At q=0 the exact expectation falls just outside the nominal interval. The paired draw is held fixed across dates, so at q=1 the difference is mechanically −2. Physical output ignores timing and compares a forced voyage with the outside option selected under discounting.

Without a consequence for defection the crew keeps six and the outfitter declines. A future value of four lost on defection sustains a return of three at all tested discounts, including a tie at 0.75. That value is stipulated. An operator receiving three from the same cargo has identical flows state by state. There is no identified credit institution here.

## D1 · What precisely does delegation buy?

Renewed permission yields 5.4 − c per round. Standing authority yields 5.4 − 1/n. Authority wins against renewal when n × c > 1, three of nine cases. A local rule using the same signal costs exactly the same by design and ties in all nine. This is an analytical equivalence, not evidence that firms dissolve. A stronger test must include a decision the original instruction could fail to cover, and allow both sides to revise instructions at measured cost.
