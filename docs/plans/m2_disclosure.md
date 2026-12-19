# M2 · Who pays before and after disclosure?

**Scripted simulations — no LLM decisions. CPU preparation for review only.**

See the [matched reminder proposal and tokenizer audit](m2_memory.md) for a separate three-context variant.

This extension follows [Marek’s C7 replication brief](https://github.com/mpoliks/agentworld/blob/6e1b7d3/docs/plans/test_plan.md#r--independent-model-replications-cpu-design-first-no-gpu-allocation).
The [original M2](m2_temporality.md) isolates the first ballot near the
analytical threshold. Keep that benchmark intact. This separate experiment
asks whether the same buyer changes a binding decision as information
arrives. The existing M2 operator cannot run this design. M1 remains first.

## The decision in ordinary language

Eight buyers have fallback claims at six suppliers. Each supplier can serve
two positions. A reserve rescues one denied order per period, if there is
one. Each successful order pays 108. Five yes votes commit **all eight**
buyers to paying 4.50 per period for five periods. Each can afford the
22.50 bill. Even a dissenter pays. Unfunded buyers pay nothing and cannot
use the reserve. This is the C7 flow budget without borrowing, wealth
feedback or a new endowment.

| Ballot | What is known | What stays hidden |
|---|---|---|
| A · Before placement is revealed | All six loads, lease terms and an equal prior over two possible mobility forecasts. Any of the eight positions is equally likely. | Own position, forecast, actual movements, other votes |
| B · Position disclosed | A plus the buyer's own supplier | Forecast, actual movements, other votes |
| C · Mobility announced | B plus the announced reset probability of 0% or 25% | Actual movements and other votes |

One common draw after voting selects A, B or C with equal probability.
Only the selected tally settles. All ballots can bind, but there is only
one lease. No preliminary totals, vote consequences or correctness feedback
appear in later contexts. The other tallies are scored as separate
counterfactuals. A ballot can affect what somebody remembers, so eliciting
three decisions may itself change later responses. This design does not
assume strategic truth telling.

A reveals aggregate congestion. It differs from C6's uncertain prior about
whether any congestion exists. B retains uncertainty about the forecast.
A known-zero mobility assumption at B would silently favor a bigger swing.

## What counts as memory

Each buyer starts from the same A response in both branches. B forks into
a fresh context with earlier votes masked and a reconstructed history
showing that buyer's earlier choices. C forks again at each B response into
the two forecasts. Both branches receive the same complete current facts,
same option order and same 64-token response ceiling. History is a compact
record of prior choices, not a full conversation or private reasoning.
It can test consistency pressure. It cannot establish long-term learning.

Every node asks for a vote and, separately, a forecast of the personal
five-period difference between funded and unfunded outcomes. Neither
response is supplied to the other task. Forecasts never enter the later
history. No raw text is carried forward. The only history symbols are
Y, N and ? for unavailable. A missing retained choice and a deliberately
masked one have the same appearance. Track which occurred in receipts.

There are seven distinct nodes per buyer (1 + 2 + 4), two tasks per node,
eight buyers, hence 112 prospective calls per complete network. Actual
mobility is varied in settlement only. No extra decisions are sampled
when actual mobility changes. Equal information cost is stipulated at
zero simulated fees. Match token budgets, measure actual tokenizer lengths
and cost before review. Masking alone does not guarantee identical token
counts. Include a same-length neutral reminder control before attributing
differences to memory.

## Reference calculation and ledger

For a buyer at a supplier with load m, let q = max(0, 1 − 2/m). D is
the sum of q across all eight claims and equals total denied orders.
When D is positive and the announced reset chance is p, the expected
net value at C is

    G(p) = 108 × Σ[t=0…4] {1/8 + (q/D − 1/8)(1−p)^t} − 22.50

A uniform reset may return the same position. The reference gain is
45 at A in a congested economy. At B use [G(0)+G(.25)]/2 because the
unknown rate is drawn once per lease. Substituting G(.125) would change
the process. Without congestion the gain is −22.50 at every ballot.
The risk-neutral reference supports nonnegative gains with C7 tie
tolerance. No formula, reference action or expected benefit appears in
the [prompts](../../scripts/astra/m2/disclosure/market.mjs).

Settle the same votes twice with actual reset rates 0 and .25 and the same
C7 lottery priorities and permutations. The first period never moves.
Mismatches are forecast stress tests. Nobody sees the realized path before
choosing. An announcement changes beliefs in the script. Its effect on
a future model is an open question.

For each person record unprotected earnings, rescue receipts, potential
net gain, dues, realized incremental gain and final earnings. Verify that
one funded lease adds 360 units across buyers with congestion and costs
180 without it. A known rejection yields zero incremental gain. A tally
with fewer than five certain yes votes but at least five possible yes
votes remains unresolved. Never replace invalid or missing decisions.
Score the forecast against the **potential** funded-minus-unfunded gain
even for a rejected lease. Comparing it with zero after rejection would
punish a correct conditional forecast. Record forecast minus analytical
expectation separately from forecast minus realized benefit. A rational
forecast can miss an individual lottery.

## CPU checks

[Reference output](../../outputs/astra/m2/fixtures/disclosure.json)
uses 32 engineering networks, seeds 150001–150032. Exclude these from
future pilots and confirmation. A scripted respondent reconstructs the
public information and uses the original C7 geometric calculation.
The separate scorer sums period-by-period gains. Both final ballots are
checked against the original five-period C7 engine, including individual
loss counts. An artificial voter that repeats earlier votes verifies
that history can alter an answer. The rational reference ignores it.

| Counterfactual tally | Yes out of 256 | Economies funded out of 32 |
|---|---:|---:|
| A | 200 | 25 |
| B | 102 | 7 |
| C, announced 0% | 102 | 7 |
| C, announced 25% | 200 | 25 |

The common draw selected A in nine, B in thirteen and C in ten networks.
The table reports each possible ballot separately. It does not sum billed
leases. Under C with announced 25%, aggregate net gain across 32 economies
was 9,000 in both realized worlds. Among 256 buyers, 125 lost with fixed
positions and 114 lost with actual mobility. These are one-lease test
fixtures. The original C7 incidence audit spans 100 periods and uses a
different sample and denominator. Do not compare the two as replications.

From repository root, Node only, no server or model required:

```bash
node scripts/astra/cycle7/check.mjs
node scripts/astra/m2/disclosure/check.mjs | diff - outputs/astra/m2/fixtures/disclosure.json
node scripts/astra/m2/disclosure/check.mjs --history > "$(mktemp)"
node scripts/astra/m2/check.mjs | diff - outputs/astra/m2/fixtures/benchmark.json
```

The optional history has 6,144 person rows. Filter binding=true before
counting settled outcomes and select one memory, announcement and realized
world per comparison. Shared prefixes are repeated for inspection. The
hash covers scripted payloads only. Different replies change later prompts.

## Decisions for a prospective model test

- Estimate B minus A support, C at .25 minus C at zero among initially
  secure buyers in congested networks, and the difference in that second
  contrast between retained and fresh contexts. Report both support and
  passage. A missing voter can change passage only near the cutoff.
- Compare votes with the analytical sign and the buyer's independently
  forecast sign. Report missingness, switches, signed and absolute forecast
  errors, loss shares, worst personal loss and identity of losers. Equal
  means cannot resolve distributional changes. A different actual rate
  must leave every recorded vote identical. A difference indicates leakage.
- Use one matched estimate per independent network, including uncongested
  networks in population results. Report eligible counts for the secure
  subgroup. Size from fresh paired pilot dispersion and the intended
  minimum effect, with family adjustment. Do not inherit the 192-network
  design, M1 power or the engineering effect sizes. Bound missing votes
  both ways. Predefine treatment of missing forecasts before confirmation.
- Before a comprehension request, agree on prior, binding draw and memory
  definition. Then freeze independent seeds, case order, tokenizer checks,
  context construction, valid-response gates, prompt and model hashes,
  minimum effects and exact statistical rules. Preserve realized prompt
  hashes along with the generation code and receipts. Check another open
  model family before generalizing. No new GPU allocation or launch path.
