**Scripted simulations — no LLM decisions**

# Agentworld · Methods briefing for Marek · Cycles 1–7

17 December 2026 · Independent CPU workstreams · [C8 follow-up](../plans/cycle8_results.md)

This summary covers scripted CPU studies only. Factory model runs are
reported separately. No Factory observations enter the estimates below.

**What survived.** Passive coordination can make independent routes less
attractive, individual plans can compete for the same spare capacity, and
a predictable chance of changing position can make insurance attractive.
We have yet to demonstrate irreversible dependence on a particular
intermediary. Several apparent effects arose from measurement choices,
limited information or assumptions embedded in the decision rule.

## Evidence by experiment

| Cycle | Supported finding | Rejection or boundary |
|---|---|---|
| [1 · reproduction](../plans/h3_replay.md) | The saved adversarial candidate replayed at .266219. Revision 464d06d changed Paradise from .265439 to .411965. | Two numerical failures survived switching NumPy versions. A changed comparator invalidated the simple historical comparison. No relaxed thresholds. |
| [2 · normalization](../plans/cycle2_exposure.md) | Holding exposure fixed brought doubled/base welfare ratios near one. Local matching still mattered. | Prototype pair weights and draw counts scaled differently. The [productivity crossing](../plans/cycle2_productivity.md) depended heavily on stipulated credit. Alternative accounting did not rerun endogenous choices. |
| [3 · withdrawal](../plans/passive_results.md) | 32 held-out histories showed temporary vulnerability when rational buyers let direct contacts lapse. | Durable dependence failed. Buyers rebuilt. Interchangeable passive service and fresh budgets limit the inference. |
| [4 · anticipation](../plans/cycle4_results.md) | In 48 histories informed buyers sometimes rationally retained exposure. Stronger hazards changed maintenance. | Equivalent replacement could preserve service. No established necessity of a particular actor or function. |
| [4B · time](../plans/temporal_results.md) | Mean welfare can recover while trading partners remain different. | Only 16 exploratory origins, four at the longest horizon. The later exact reconstruction null explains the observed network changes. |
| [5 · specialization](../plans/cycle5_pilot.md) and [5B](../plans/cycle5b_results.md) | In 96 new histories rotation widened the best-to-next effort gap by .01356 [.00653,.02060]. Average options and access can diverge. | Direction survived, a .02 minimum was unresolved. Relationship learning and forgetting are stipulated. |
| [5C · simultaneous claims](../plans/cycle5c_results.md) | In 320 histories fixed individual access exceeded maximum collective access by 13.67 points at two slots. Rotation gained 6.29 points at two and lost 4.10 at three. | Independent proposals, pooling and alternative deadlines broke the ranking. A reservation is distinct from delivery. |
| [6 · consent](../plans/cycle6_results.md) | In 119 of 146 benefiting histories a majority initially rejected equal dues. Mutual provision kept operating through payment constraints. | The voluntary advantage reversed on 192 held-out histories. All 558 exposed approved and all 978 safe rejected. Removing monitoring alone cut earlier harm from 66.99% to 38.87%. |
| [7 · mobility](../plans/cycle7_results.md) | Of 192 histories, 23 funded with fixed positions and 144 with anticipated .25 reassignment. Exact enumeration found 39 always-approving, 55 always-rejecting and 98 switching economies under mixed types. | The five-period threshold .2043 follows analytically. Learned persistence faded after reassignment stopped. No evidence of permanent hysteresis. |

**Distributional update.** Reconstructing the 144 congested C7 histories
gives 37/1,152 people worse off under real .25 reassignment and 614/1,152
under imagined .25 (3.21% versus 53.30%). Both initially voted unanimously,
funded continuously and gained nine per person per epoch on average. These
are realized individual comparisons under fixed beliefs. Neither condition
learned. [Conditional ledger](../../outputs/astra/cycle8/audit.csv).

**C8 follow-up.** The experiment supplies final demand. Swapping the
margin changes the prescribed vote because it changes whose expected
receipts cover the protection fee. This identifies a payoff threshold.
Whether agents spontaneously bargain, organize production or create new
demand remains untested.

## Proposed language-model tests

These proposals are listed in priority order. Report any future model
decisions separately from the scripted benchmarks and Factory runs.

1. **C7 three decisions.** Give an agent a budget and anonymous prior,
   reveal its position, then a truthful announced transition rule. Independently
   manipulate subsequently observed mobility. Use new contexts for matched
   information sets alongside history-preserving conversations. Compare
   actual purchase votes to the analytical frontier, separately measuring
   comprehension, forecast error and experienced net gains.
2. **C5C congested fallback.** With identical menus test private nominations,
   shared capacity disclosure and permission to negotiate. Compare deliveries
   to the exact Hall bound and an arrival-order script. This is the cleanest
   coordination test because feasibility is independently certifiable.
3. **C3 withdrawal.** Offer redundant routes with explicit maintenance
   bills. Hide the realized removal date, include no-withdrawal and
   provider-replacement controls, and measure rebuilding and lifetime costs.
   Check the negative result as seriously as the short-run shock.
4. **C8 margin swap.** Replay identical orders, inputs, capacities, outages
   and deliveries for each matched pair. Vary only the division of the
   margin. Hold total surplus and the offered acquisition price fixed.
   Ask the buyer to choose protection, a service guarantee, acquisition
   or no intervention. Independently ask the seller to accept or decline
   the same acquisition offer, without revealing the buyer's response.
   Record `buyer_choice` and `seller_consent` separately under the same case
   ID. Flag missing or invalid responses separately. Count a joint agreement
   only if the buyer chooses acquisition and the seller explicitly accepts.
   Score choices after the fixed replay so they cannot change its flows.

Freeze the economic cases, reference policies, model and prompt hashes,
sampling settings, token budgets, invalid-action fallback, outcomes and
fresh seeds before launch. Give every arm the same information price.
Record parsed actions and machine-verified settlements. Treat independent
economies as clusters. Repeated completions, buyers and dates are nested.
Start with a small comprehension pilot and set sample size from paired
dispersion. Compare multiple model families before attributing behavior
to language-model agents generally. No inference has been run here.

## Coordination

Upstream main a5d902b records the F3 Factory V2 stage 3 launch. No open
PRs appeared at the session check. F3 asks about joint building under
treatment and noise. The closest conceptual overlaps are C5C allocation
and C6 collective provision. The CPU studies offer scripted nulls and
feasibility checks. They use separate engines and no operator batch data.
Keep F3 pinned and await Marek's review before any model replication.
All internal freezes were on dedicated branches. No shared-main merge.
