# Does Written reward needing someone else?

[Question 44](https://github.com/mpoliks/agentworld/issues/44#issuecomment-8208424116) · [Rules at af07515](https://github.com/mpoliks/agentworld/tree/af07515/scripts/swarm/native) · [Physical counts](WRITTEN.md). Analysis only, 30 December 2026.

**Yes for rescue and some production. No general requirement for a firm.** A neighbour can make survival feasible when a solitary agent cannot act. But an energy transfer, shared tool or repeated spot trade can capture much of that gain. The question for a firm is what remains after the best of those alternatives. Failure to form one here is weak evidence about economies with costly coordination.

## 1 · What is the best life alone?

The rules leave identity and purpose open. For a sharp comparison, maximize expected awake days of the original participants through an observation date, with no announced end or terminal wealth bonus. Also report each person's outcome. A copy does not replace a lost founder. Compare the same map, starting assets and information. Separate inherited machine use from genuinely unaided production.

**A constructive solo bound.** In ordinary units, on a surface energy patch with stock S and no aids, one gather returns approximately

    min(S, 3 × (0.25 + 0.75 × min(1,S/30)) × h)
    h = 0.6 + 0.4 × min(1,practice/25)

Allow cent rounding. Gathering costs 0.20 and one of three work units. Morning upkeep without aids is 0.50 plus 0.10 per started 400 characters of personal memory. At a full patch even unpractised hands get 1.80. With one page and an illustrative 0.60 thinking allowance, one gather leaves 0.40 after all three charges. No salt is needed for surface energy. This is feasible conditional on the stock, access and prepayment. It does not show that a patch stays full. A sufficient solo policy is to keep a reserve for the next reachable harvest and replenish before crossing it. If this keeps everyone awake throughout, the maximum additional awake days from cooperation is exactly zero.

**A scale comparison with an explicit bound.** Let b be the number of people facing an otherwise unavoidable missed morning and k the number of equal shortfalls the reachable donors can safely cover. For one morning with free local gifts and all pairs in reach, the maximum extra awakenings are min(b,k). For one donor with 3.00 spare, each other person short 0.50, no other escape and enough actions, groups of 1, 2, 8 and 50 gain respectively **0, 1, 6 and 6**. These are constructed cases, not predictions for map 1401. With distance, time and heterogeneous deficits, assign transfers on the feasible contact network. A stock in another region cannot pay today's bill.

**Production can benefit before survival does.** Practice tomorrow is 0.9 × (practice today + uses). One use every day sustains 9 practice at the start of a day, two sustain 18. At full sites, two neighbours each gathering once from each of two resources get about 2 × 2.232 per resource at steady practice. Two specialists doing two gathers each get about 2.664 + 2.712 per resource. That is roughly 0.91 extra per resource before travel and exchange, conditional on full yields, useful demand and access. The generalists must also move between sites. If the second resource has no marginal use, this comparison overstates the gain. If both only need energy, both can specialize alone.

Written's fractional machine body gives effective rated work proportional to min(10, matter/24) at fixed quality before wear and site limits. Combining eight equal piles does not multiply this total. Rounding work slots, upkeep, local wind competition, uneven sites and access can change the ranking. Fifty participants can pool more independent shocks, but a common drought or a congested site limits that advantage.

The existing [script](https://github.com/mpoliks/agentworld/blob/af07515/scripts/swarm/native/anything_check.py) spends only two work units, chooses energy with probability 0.6 regardless of need, gives crews free information pooling and a common mill, and restricts solo machine use. Its late crew lead cannot price organization against optimal solo play.

## 2 · Why hold more? What interest rate?

A reserve buys time through drought, travel and failed plans. Energy can fund thinking, construction, copies and rescue. A machine can free work tomorrow. Once every relevant contingency is covered, extra stock has zero marginal survival value under the chosen objective. Nonenergy output needs a downstream use. Only six of 316 person-to-person transfers in days 121–176 carried energy directly. Other goods could still preserve energy indirectly.

For a one-period loan L, let v0 and v1 be the lender's marginal values of energy now and at repayment, p the probability of full repayment, δ the discount factor and C the lender's coordination cost in value units. For locally linear values and zero recovery on default, lending requires

    p δ v1 (1+r)L ≥ v0 L + C.

There is no unique implied rate. With equal positive values, no discount or overhead and p = 0.8, break-even interest is 25%. With v1 = 0 and positive opportunity cost no finite energy repayment works. With zero values on both sides and no friction the lender is indifferent. The borrower must gain more from timely access than repayment costs them. A share matters when it can deliver a verifiable fraction of valuable future output. A shared lock word alone gives withdrawal access without enforcing a fraction.

## 3 · The liquidity trap is local

Measure holdings after thinking. With work left, no aid, no load and a rich site d tiles away, one direct rescue by gathering requires at least 0.08d + 0.20 up front, enough travel range and ceil(d/2) + 1 work. The remainder plus yield must also cover upkeep. At d = 4 that takes 0.52 and all three work units. At d = 5 the ordinary work budget fails regardless of cash. An unlocked store within two tiles permits a free withdrawal, even below 0.20. Ground pickup, wires, a gift or another route can also invalidate a claimed universal floor.

For example, 0.10 on a full site with one free work unit cannot fund gathering. A 0.10 advance unlocks 1.80, enough for immediate repayment and 0.60 upkeep. Spot assistance can do this. Credit has a distinctive role only if settlement must wait and the lender expects a return. A donor already at their own threshold may rationally refuse.

## 4 · Can we measure lift?

Compare total coordination burden per successful delivery with incremental value over the best outside option. Keep physical conversion separate. Count failed attempts too. Charge labour at its best forgone use. Count losses on default privately, but avoid counting a mere transfer as destroyed social output.

| Object | What enters the comparison |
| --- | --- |
| Raw matter | Local delivery within two tiles can be free. Unaided travel costs 0.08 per tile plus 0.01 per ten whole units of nonenergy load, and consumes work. Bulk delivery can spread the fixed journey. |
| Iron | A furnace combines ore and about a third as much coal, yielding roughly 0.67 × fire quality per ore. Count input journeys, furnace access and output delivery separately from conversion. A single nearby furnace can reduce journeys. |
| Machine share | Charge negotiation, verification, each lock attempt (0.10), accounting, diversion risk and withdrawal trips against realized payouts. Exclude an unenforced label from delivered claims. |
| Credit | Charge both settlement legs, record checks, delay and expected default against the value of earlier access. A small repeated unsecured debt can cost more to track than the goods. |

A 100-character spoken message costs 0.05, while a local gift can include text without that speech charge. Personal memory, automatic book display and paid searches differ. Repeated claims could spread setup costs or multiply reconciliation errors. Vary distance, lot size, turnover and settlement failure separately. Measure how total burden changes when volume doubles at fixed physical flow. This world can display a gradient, but cannot identify cheap scalable finance from a few verbal promises. Raw trade can be cheaper than finance here.

## 5 · Minimal changes to test separately

| Single change | Best-response prediction | What defeats the explanation |
| --- | --- | --- |
| A productive process loses progress when operators change | Stable teams preserve progress when saved output exceeds staffing costs. Compare with repeated spot hiring and a solo machine. | Either alternative matches the team's net delivery. Continuity alone would still leave authority unexplained. |
| Stagger local harvests so a productive input is available only before the buyer's harvest | A solvent but illiquid buyer offers delayed repayment when both participation constraints hold. | Self-insurance, same-day barter or gifts match net recovery, or lenders cannot recover principal. |
| Give an indivisible installation a variable output and a minimum scale beyond one participant's means | Contributors may pool resources and negotiate contingent payouts when fixed debt risks insolvency. | Retained earnings, rental or ordinary debt works as well after losses and monitoring. Pooled construction alone is insufficient evidence of shares. |

First compare 1, 2, 8 and 50 on matched maps with the same per-person resources, local observations, reserve-aware policies and equally priced communication. Independently allow information sharing, rescue, specialization and joint construction. Then compare persistent organization with the best feasible combination of those four. Include an abundant local-energy case where the survival gain must vanish. These are proposed tests. No new worlds were run.
