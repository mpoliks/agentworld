# The temporal production of property

**Scripted simulations — no LLM decisions.** Independent H6 study. [Plan](../../plans/h6_duration.md) frozen at 37b3cb7, core implementation 15572be. No Sandbox data or model calls.

**The original four holders kept 90.27% of subsequent payments after their 100-period rights expired when cash earnings bought additional lottery entries.** Their share was 50.05% when earnings stayed outside the collateral pool. This is a result about a particular method of allocating rights. It does not show spontaneous invention of property, a permanent class or an efficiency gain.

## What changes at expiry

Eight initially equal actors each have four cash. Four assets deliver 1.25 each period at a cost of one, leaving one quarter per claim. Each four cash buys one refundable collateral lot. Four lots are sampled uniformly without replacement, allowing multiple awards. The initial term D is 1, 5, 20 or 100. At date 100 all claims expire and collateral returns. In periods 101–200 all rights last one period. Gross physical output is 1,000 and operating costs 800 in every history. Replacement of claims is costless. Services sell externally by assumption, with no price response or internal demand.

A saves all receipts outside the collateral pool. B reinvests them. C adds a voluntary secondary market at the midpoint of each multi-period contract. Urgent sellers discount future proceeds by half, patient buyers pay collateral plus half remaining surplus. The choice is strictly attractive under these myopic valuations. Timing changes both the number of opportunities and the liquidity needed. The design has no bequests, productivity differences, privileged renewal, strategic investment policy or command over production.

## After expiry

The primary outcome is the share of second-half payments received by the two people with the most first-half payments (randomized ties). This group can differ across arms. The original four are identical within each matched history, providing a separate fixed-identity check. Equal-chance references are 25% and 50%.

| Initial term | Top two, A | Top two, B | Top two, C | Original four, B | Mean resales, C |
|---:|---:|---:|---:|---:|---:|
|1|24.97%|31.86%|31.86%|52.00%|0|
|5|24.89%|39.22%|37.35%|56.41%|17.96|
|20|25.03%|47.95%|47.76%|70.05%|3.82|
|100|25.14%|45.27%|49.48%|90.27%|0.89|

256 fresh matched histories (1000–1255), after 16 development histories. The following intervals are approximate paired 95% Monte Carlo intervals across histories, in percentage points. Periods and arms are repeated observations.

| Primary contrasts for the top two | Periods 101–200 | Periods 181–200 |
|---|---:|---:|
| B100 minus B1 | +13.41 [12.83, 13.99] | +14.36 [13.41, 15.30] |
| B100 minus A100 | +20.13 [19.73, 20.54] | +21.17 [20.45, 21.88] |

Both clear the two-point threshold and persist to the last window. The relationship is not monotone for the top two. In B100 all four initial holders tie at expiry. In B20 some win repeatedly before expiry. All eight participants received at least one post-expiry payment in every run. In illustrative B100 history 1000, the first four holders by identity were 0, 1, 4 and 6. The eight terminal balances in index order were 47.75, 49.25, 5.75, 6.25, 57.50, 5.75, 53.50 and 6.25. Balances total 232 including endowments.

## Why the advantage survives

At expiry in B100 each of four holders owns 29 cash and can post seven lots. Everyone else has four cash and can post one. The initial group therefore has 28/32 = 87.5% of expected payments in period 101 immediately from the rule. Later draws and reinvestment raise its realized average to 90.27%. In A100 the same wealth exists but all eight have equal draw weight. Wealth differences alone confer no selection advantage there. Even B1 exceeds the 25% benchmark, so long terms are not necessary for persistence.

Resale changes the top-two share by −1.87 pp at D=5 and +4.21 pp at D=100. In C100 the sale price is 10.25 at the midpoint. Outsiders have only four cash, while early holders have received 12.50 free cash. Only insiders can buy. The original group's subsequent share changes by less than 0.1 pp relative to B100. The top-two result partly reflects who becomes a leader. It cannot establish that resale generally concentrates control.

**Post hoc sensitivity.** Starting at B100 expiry, redraw one lot at a time with all remaining lots of a winner removed for that period. This permits one award per person while retaining wealth weights. The original four receive 83.61%, down 6.66 pp [−6.91, −6.40]. The [cap check](cap.json) first reconstructs the original-holder share exactly in each uncapped history. Single-award limits reduce persistence but leave the unequal odds intact.

## Reproduction

[Results](summary.json) arrays give mean, Monte Carlo standard error and interval endpoints. The fields share, end and original correspond to the top two, final-window top two and original four. HHI is the sum of squared shares. Terminal minimum and maximum include saved earnings. The illustrative trace remains outside Git. Each day records payment recipients, transfers, liquid and saved balances. Amounts in traces are eighths. Final wealth uses ordinary units.

```bash
python -m pytest -q scripts/astra/duration
python -m scripts.astra.duration.study held /tmp/h6-new-duration
python -m scripts.astra.duration.cap > /tmp/h6-new-duration/cap.json
cmp /tmp/h6-new-duration/summary.json docs/research/duration/summary.json
cmp /tmp/h6-new-duration/cap.json docs/research/duration/cap.json
```
