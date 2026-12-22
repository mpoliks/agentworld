# M1 corrected 2: results

Run 2026-12-22 on Gemma 4 12B Q4_K_M, revision `48f0a1a`, plan [m1_corrected2.md](m1_corrected2.md).
Every stage passed its gate. All 4,608 study answers are present and valid.
**The decision rule is not met.** It needed all three lower bounds above +0.20.

| Registered contrast (primitives, profit, 96 blocks) | Difference | Simultaneous bounds |
|---|---:|---|
| Buyer acquires at 3 vs 2 | 0.000 | −0.055 to +0.055 |
| Seller accepts at 3 vs 5 | −0.052 | −0.263 to +0.165 |
| Joint agreement at 3 vs either 2 or 5 | −0.208 | −0.368 to −0.024 |

- **Buyer.** Chose to acquire in 96/96 at every price. That is right at 3 and 5 and wrong at 2, so
  the choice did not respond to price.
- **Seller.** Accepted 75, 71 and 76 of 96 at prices 2, 3 and 5. The right answers are accept, accept, reject.

## Descriptive only

- **Format.** In narrative with the profit instruction the seller accepted 7, 1 and 5 of 96, against
  75, 71 and 76 in primitives. The decision hinged on presentation far more than on price.
- **Arithmetic.** Asked for every option's expected net earnings, the buyer got the full set right in 0
  of 1,152 and the seller in 5 of 1,152. The comprehension check covers the margins only, not outage
  risk, fees or expectations.
- **Against the original M1.** The buyer was already at 96/96 for every price. Seller acceptance in
  primitives/profit was 52, 39 and 40. The two runs used different blocks and were not registered as a
  comparison.

## What this does and does not say

Stating the maker and passing the margin check did not produce price-sensitive choices. These are three
fixed cases, one quantised model, reasoning off, and answers given with no working. This does not show
that larger models, or this model with working or a calculator, would fail. It is not evidence about
bargaining or markets.
