# G1 · What is production for?

**Scripted simulations — no LLM decisions.** Exploratory design for #30 tasks
3–4. Separate from Factory. No model pilot or claim of endogenous demand.
The original rules and results remain intact.

## Game specified before running controls

Eight participants form four fixed pairs with complementary specialties A
and B. Identities are exchangeable at assignment. Each needs one A and one B
per unit of final use. Every complete bundle is used immediately and gives its
holder one point. No points for production, tools, trades or money. Goods
expire at turn end. A turn is one simultaneous choice per participant.

* Home makes one complete bundle independently.
* Build spends the turn on equipment for the next three calendar turns.
  Rebuilding replaces it. Existing equipment loses one turn of life each
  turn regardless of action.
* Offer makes two units of the specialty, four with equipment. If both
  offer, they exchange the largest equal lot up to half of each output.
  Each then uses as many bundles as possible. An unmatched offer yields
  no use. There is no forced trade.
* Export is available to one randomly selected partner per pair when an
  order exists. Two specialty units buy three complete bundles from outside.
  Track imported consumption separately. No export bonus from equipment.
* Cycle turns specialty output into replacement equipment for three turns.
  It requires current equipment and uses up all output. Idle does nothing.

This deliberately small market isolates coordination. The terms of trade,
complementarity, final use, fixed partners, exchange rule, tool lifetime and
outside purchasing power are imposed. Participants can always choose Home.
Mutual offers can outperform Home through specialization, yet each party
risks losing a turn. In the flat technology control equipment adds no output.
A second control removes bilateral offers. Neither the benefits of trade nor
the rule for exchange are discoveries about real markets.

Each pair has an independent, seed-indexed sequence of order recipients,
precomputed separately from policy draws. Stay has orders for all 51 turns,
leave for turns 1–8 only, never for none. This is a sharp exit with no taper.
The leave and stay arms share the same initial conditions and draws.
Agents see current orders and equipment, with no future order information.
Compare turns 12–51 separately from adjustment on 9–11.

## Outcomes and exact benchmark

Primary proposal before model play: total final bundles used on turns 12–51
per participant-turn (320 opportunities), paired leave minus stay by seed.
Also report domestic use separately, imports, actual exchanges, unmatched
offers, individual minima and whole-game efficiency. A loss of imported
bundles can mechanically drive the primary contrast. Domestic use relative
to never and the no-trade bound distinguishes substitution from lost imports.
Do not infer cooperation from a high total alone.

For each pair solve backward from zero terminal payoff. State is the two
remaining equipment lives (16 states). Maximize current combined use plus
the next state's value over feasible joint moves given the realized order.
Pairs share no constraints so the four maxima add. This is a full-information
upper bound, not a behavioral policy. Either recipient yields the same export
plus Home value. A no-trade optimum is two Home bundles per pair-turn
without orders and four with orders. Count the whole 51 turns from zero
equipment for efficiency to account for the cost of building before scoring.

Use 200 matched scripted seeds 820001–820200. Contrast home, export when
eligible else home, independent uniform legal moves, equipment cycling,
and a conditional policy that exports or uses Home while orders exist,
otherwise builds and trades if both equipped. The latter is a scripted
coordination example. Include a random policy restricted to Home/Offer,
and a one-sided deviation to Home. Flag an uninformative game if random
or cycling reaches the coordinated policy's mean late use after withdrawal,
or if coordination cannot beat the no-trade bound. Explore failure when
equipment adds no productivity. Report paired uncertainty across histories.
No tuning to pass. Freeze final measures, fresh seeds and interpretation
separately after review before any inference.
