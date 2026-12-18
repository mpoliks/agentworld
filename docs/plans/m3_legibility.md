# M3 — The Economic Production of Legibility

**Prospective design for discussion · no implementation, inference or launch request**

Can a participant recognize that it needs help, obtain it voluntarily and
earn more after paying for it? Does a second agent add anything beyond an
ordinary calculator? These questions separate the ability to use a result,
the ability to produce it and the ability to decide when to buy it.

[Marek's Tensorbook report](https://github.com/mpoliks/agentworld/pull/2#issuecomment-7845564296)
motivates the design. The four M1 pilot blocks establish feasibility. The
reported table advantage could reflect parsing, arithmetic, presentation
or the salience of a particular action. Factory's rest comparison concerns
a different economy. Neither supplies M3 observations. Leave the Factory
probe, M1 decision rule, Tensorbook study and M2 proposal unchanged.

## One worked decision

At kit price 2 a consortium that acquires earns 41. Buying a service
guarantee earns 42. A report that changes that particular decision creates
one unit of gross private benefit. At a fee of 0.50 the buyer keeps 0.50.
At 1 the gain vanishes. At 2 the buyer loses one unit despite choosing
correctly. If the original choice was already optimal, every positive fee
lowers earnings. These are counterfactual examples, never shown to participants.

The [M1 ledger](m1_margin_swap.md) supplies the following design checks.
The last column bounds the gain from correcting even the worst legal action.

| Role | Kit price | Best decision | Best earnings | Best minus worst |
|---|---:|---|---:|---:|
| Consortium | 2 | Guarantee | 42 | 3 |
| Consortium | 3 | Acquire | 38 | 6 |
| Consortium | 5 | Acquire | 32 | 16 |
| Seller | 2 | Accept | 8 | 4.5 |
| Seller | 3 | Accept | 8 | 1 |
| Seller | 5 | Decline | 14 | 6 |

Hold physical inputs, deliveries, prices within each case, outage probabilities,
outside options and offers fixed across assistance conditions. Demand remains
external. Buyers score conditional on implementation. Sellers always see the
offer. Use independent private contexts, no other party's response, no
bargaining, no feedback and no settlement inferred from one choice.
A participant maximizes its own expected earnings after fees. Open management
instructions belong in a separate exploratory replication.

## Experiment 1 · What work helps?

Randomize access within each case. Every arm receives the same underlying
facts. Add derived information only where indicated. Match action codes and
ordering within a block and counterbalance across blocks. Never indicate
which action the experimenter prefers.

| Arm | What the participant receives | Comparison |
|---|---|---|
| A | Economic facts in ordinary prose | Starting point |
| B | Identical facts in labeled numeric fields | B−A tests organization |
| C | B plus unevaluated earnings expressions for every action | C−B tests formulation |
| D | C plus optional deterministic arithmetic evaluation | D−C tests access to arithmetic |
| E | C plus all correct evaluated answers, in original order | E−C tests supplied computation |
| F | C plus a separate model's estimates in E's format | F−E measures the cost or benefit of substituting a fallible producer |
| G | C plus an optional quoted service before choosing | Compare against the same no-service decision process in experiment 2 |

In D let the participant request evaluation of any subset of the displayed
expressions once. Return only requested numbers. No ranking or recommendation.
C gets the same opportunity to reconsider with its existing information.
Record requests and unused access. A tool offer is the treatment. Comparing
only users with nonusers would select on the participant's own difficulty.

For F, generate one report per case and block in a fresh context with the
same economic information, no counterpart vote, no fee and no future
participant decision. No selection, correction or retries. Archive its
independent payoff errors. Render valid reports identically to E. A failed
report returns an unavailable notice. The participant can still decide.

Two diagnostic controls separate advice from presentation.

- Replay the identical F report under neutral and attributed headings, both
  truthful. This isolates attribution with numbers held constant.
- Compare F to the same report plus the adviser's recommended action.
  E and F alone contain no recommendation. Test whether a recommendation
  increases reliance even when the underlying figures are wrong. Include
  an equally formatted restatement of C without new figures as a placebo.

Use a separate fresh task to elicit all payoff estimates without voting.
Score exactness and absolute error independently. Do not feed checks back
to the decision maker or claim they reveal any single reply's reasoning.

## Experiment 2 · Who buys, and does buying pay?

Start each independent trial with C. The participant sees the service
description, fee and payment consequences before seeing any output. Offer
one of two products separately, a verified calculation as in E or an
independent unverified estimate as in F. Disclose the distinction. Give no
accuracy promise for F. Add a matched condition with free D available
alongside the offer to test whether paid demand survives self-service.

1. Randomize a single take-it-or-leave-it fee from 0, 0.5, 1, 2 and 17
   economic units. The same schedule applies to all cases. With no liquidity
   constraint, 17 is affordable and exceeds every feasible private gain.
   Permit negative net earnings. These are simulated fees, never GPU charges.
2. Request only buy or decline. After acceptance deliver the specified
   report and debit the fee once on valid delivery, even if ignored or wrong.
   Refund unavailable reports. Declining preserves every original action at
   zero charge. No resale, future value or private benefits from ownership.
3. Request an action whether the offer was accepted or declined. Evaluate
   with the unchanged ledger. Record the fee separately. Never let generated
   text modify prices or balances.
4. Match each offer to a no-offer control with the same decision stages,
   calculator access and reconsideration time. The control acknowledges
   the case before choosing. Include free automatic delivery to distinguish
   reluctance to request help from inability to use it.

Reuse a given F report across matched price offers within a case and block.
Hide it until delivery. Each participant sees just one quote. Keep all
trials stateless and randomize order. Report purchase probability at each
fee. Never infer a precise individual reservation price from independent draws.
A decline at zero may reflect friction or mistrust. Purchases at 17 flag
failure of the specified private payoff account, including possible confusion
about fees. Keep those responses in the analysis.

## Accounting and decisions

Let V(a) denote the role's expected earnings for action a, R its regret
relative to the best action and f the fee actually paid. Within matched
offer and no-offer trials compute

    gross improvement = V(offer action) − V(control action)
                      = R(control action) − R(offer action)
    private net gain  = gross improvement − f
    provider receipts = f
    combined gain     = gross improvement − incremental real service cost

Do not subtract the transfer twice. Include computation, failed attempts,
coordination and verification in resource use. Record model calls, prompt
and output tokens, calculator evaluations, latency and measured hardware
cost separately. For experimental precomputation, report both total lab
cost and the marginal resources required to supply a purchased report.
No assumed conversion from dollars to economic units. Report the break-even
real cost in model units and a sensitivity curve. Combined gain covers the
decision maker and provider only. It is not a measure of whole-economy welfare.

Report independently by role, kit price and assistance condition. Include
action frequencies, consent, joint agreement, regret, fee uptake, deliveries,
net gains, share worse off, error distributions and invalid replies. A
missing decision is unknown. Bound its earnings by the role's legal range
and uncertain fees by zero and the quoted fee. Never code missing as refusal.

### Proposed primary comparisons

Use the consortium as the primary role and weight the three kit prices equally.
Sellers and bilateral outcomes are prespecified secondary results.

1. Does access to arithmetic lower regret? Mean C regret minus D regret.
2. Does demand for a verified report respond to price? Purchase rate at
   0.5 minus purchase rate at 2, both without a free calculator.
3. Does access to a paid verified report improve private earnings? Mean
   net gain at 0.5 versus matched no offer, without a free calculator.
   Include every offered trial, even refusals and failed deliveries.

For each directional claim require a simultaneous lower bound above zero.
An upper bound at or below zero contradicts it. Otherwise report unresolved.
A demand claim also requires positive uptake at a positive fee. Report
effect sizes even when direction is clear. A fee response alone cannot
establish beneficial intermediation. Test G with free D and model estimates
as secondary comparisons. Report the high-fee control before interpreting
purchases as evidence of economic judgment.

One independent decoding block contains the matched conditions and its
own adviser draws. Aggregate within block before uncertainty estimation.
Use block-level paired intervals with Bonferroni adjustment across the three
primary claims and worst-case missingness bounds. No independent sample
credit for more roles, prices, reused reports or repeated prompts. These
are repeated model decisions in three fixed cases. Use new, disjoint
engineering and study seeds. Never pool hardware, models or M1 observations.

## What would change the theory?

- If B works as well as E, better formatting may explain most of the effect.
- If E helps but D goes unused, recognizing the need for calculation
  deserves separate study. A tool being available does not ensure use.
- If free D eliminates paid demand, self-service may displace intermediation.
- If buyers pay but lose money, the provider can earn revenue without
  improving the buyer's position. If the adviser is fallible, it can also
  destroy value before charging anything.
- If paid help improves net earnings even with free arithmetic available,
  investigate delegation, trust and effort separately before attributing
  a mechanism.

This tests a narrow interpretation of [drag](../concepts/exocapitalism.md),
the work of making an economic situation legible. The experiment supplies
the provider, product, prices and opportunity to buy. A spontaneous market
would require participants to propose services, find clients and sustain
supply at a cost. That remains an open question.

## Decisions before any launch proposal

Review the two experiments separately after the Factory probe and M1 study.
Keep the M1 primary comparison intact regardless of the results. For M3,
freeze exact prompts, labels, response schemas, valid delivery rules,
independent seed schedule, model and hardware pin, token budgets, operational
failure gates, minimum meaningful effects, power and sample size before
confirmation. Check that the selected intervals cover boundary cases.
Require scripted checks for never buy, always buy, perfect unaided choice,
free substitution, incorrect advice, delivery failure and missing consent.
Verify invariance and fee accounting against the M1 ledger. No implementation,
resource allocation or operator scheduling is requested in this draft.
