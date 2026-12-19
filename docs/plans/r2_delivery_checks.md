# C5C · When can sharing a queue help?

**Scripted simulations — no LLM decisions.** Engineering checks for the
[delivery proposal](r2_collective_delivery.md). No Factory evidence.
Only **two** reused benchmark seeds. Five snapshots per seed with eight
buyers each. The 40 opportunities in each row are repeated measurements.
No significance tests, power estimate or claim about model behaviour.

## What was measured

Regenerate fixed and rotating menus from the C5B screen using C5C bench
seeds 100701 and 100702. All 160 buyer probes matched local archived
bench inputs exactly. No original outcome was changed. Remove the principal
link and apply the original affordability, .60 knowledge and 12-day filters.
Order by reconstruction time, cost and supplier ID. Use the original
priority order, hidden throughout. At each snapshot collect eight private
first choices once. Fork those choices into four arms. Each gets eight
simultaneous notes followed by eight final nominations, 72 calls to a
script per snapshot and condition including the shared first choices.

- Private repeats the first choice.
- Counts shows demand for each supplier. Claimants on oversubscribed
  suppliers switch to their first eligible route with apparent spare
  capacity, if any. This can move an entire queue together.
- Sham adds eight neutral notices. This script ignores them by construction.
- Board publishes simultaneous claims. When claims match the crowded
  count, the lowest buyer IDs up to capacity stay. Others use the counts
  rule. This arbitrary convention knows neither priority nor other menus.
  It can trap a buyer with no other route. No negotiation is inferred.

Passes and malformed nominations remain distinct. Neither reserves a slot.
Notes are limited to 48 printable ASCII characters. Invalid notes are
masked. Unsupported structured claims are counted against the sender's
first nomination. Free prose has no automated truth assessment. No note
can execute a reservation. The arrival comparator takes the first free
eligible route in priority order. Confirm both private and flexible arrival
assignments against the original implementation. Require exhaustive search,
Hall deficiency and augmenting paths to agree on maximum reservations M.

## Results at two slots per supplier

Each cell counts opportunities out of 40. I counts buyers with a route.
At the illustrative .65 daily service probability every reservation
delivered, so actual reservation and delivery counts coincide here.

| Seed | Menu | I | M | Private | Counts | Sham | Board | Arrival |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 100701 | Fixed | 40 | 35 | 35 | 35 | 35 | 35 | 35 |
| 100702 | Fixed | 40 | 35 | 35 | 35 | 35 | 35 | 35 |
| 100701 | Rotating | 37 | 36 | 31 | 33 | 33 | 33 | 34 |
| 100702 | Rotating | 36 | 36 | 28 | 32 | 32 | 29 | 30 |

No fixed buyer had a second eligible fallback. At three slots all fixed
buyers could reserve. Rotating menus gave multiple options on 29 and 30
occasions respectively. Seed 100702 at two slots shows how coordination
can fail even when M equals I. Constructed tests additionally show both
signs for board minus counts, including a case where one flexible buyer
must move but the public convention tells that buyer to stay.

## Does a reservation become output?

A supplier is available to all its reserved customers on a given day or
to none. Compare the first 32 bits of SHA-256 of
`r2/service/seed/snapshot/supplier/day` (decimal indices, zero based after
seed) divided by 2^32 to .65 or .10. Share this calendar across menus,
capacities and policies. A route ready at T can deliver once from T through
12 inclusive, including day zero for existing capabilities. Hold slots
until the deadline. Charge accepted reconstruction even on failure. The
.10 stress case is exploratory, introduced after seeing perfect execution
at .65. Neither probability is calibrated.

With rotating links, seed 100701 and two slots at .10, the maximum-count
assignment reserved 36 and delivered 22. Counts reserved 33 and delivered
25. A hindsight upper bound of 26 follows by deleting edges with no live
day after or at readiness and solving the matching again. No policy sees
that graph. This example depends on the selected maximum matching and
calendar. It establishes no general ranking of policies.

Count gaps separately as I−M, M−R and R−D. The last measures failures on
reserved routes. Hindsight measures physical feasibility with perfect
advance information. It is an upper bound, not a deployable policy.

## Reproduction and limits

From the repository root with Node 18 or later

```bash
set -eo pipefail
node scripts/astra/replication/check_delivery.mjs | diff - outputs/astra/replication/delivery.json
node scripts/astra/cycle5c/check.mjs
.venv/bin/python scripts/astra/replication/controls.py
```

[Aggregate checks and digest](../../outputs/astra/replication/delivery.json)
include both capacities and calendars. Reconstruction cost is recorded.
No inference, message pricing, token matching or surplus comparison here.
Before a pilot distinguish single-route negative controls, flexible
congestion and feasible but collision-prone networks prospectively. Mask
and match rendered inputs, rotate public labels independently of priority,
price communication and freeze the service law. Retain all outcomes.
A bargaining test still requires rights, costs and explicit trade consent.

Follow-up — [equal-probability switching across 320 archived histories](r2_synchrony.md).
