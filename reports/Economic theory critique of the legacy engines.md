# Economic theory critique of the legacy engines

Written 2026-12-14, in conversation with Claude, about the α-engine and
exo-engine now in [`legacy/`](../legacy/). Paths below are as they were then:
`engine/...` is now `legacy/engine/...`. This critique motivated the
rebuild in [`lab/`](../lab/) and the plan in
[`docs/plans/experiment_generator.md`](../docs/plans/experiment_generator.md).
The full literature review that followed is
[`Agentworld agent economy experiments.md`](Agentworld%20agent%20economy%20experiments.md).

The repo has a sharp, defensible core idea. The mainstream literature backs it up more than the docs let on. But the engine assumes the most important part rather than deriving it. Below is the theory as the repo states it, then an economist's critique.

## The argument

**The starting point is Coase, by way of Krier.** Firms, brokers and regulators exist because transactions are expensive. If AI agents cut search, negotiation and enforcement costs by orders of magnitude, most of that layer should dissolve. Most bargains then clear directly, and the binding constraint becomes what people want rather than friction. That's "Smoothworld."

**Bratton's counter-hypothesis is that the same falling costs could multiply intermediation.** If an extra layer of pricing costs almost nothing, agents spawn sub-markets on top of sub-markets. Measured activity explodes while welfare doesn't. That's "Baroqueworld." `fractal_folding.md` gives four reasons it could be the default:
- what gets measured gets optimized;
- each extra layer is nearly free to add;
- an arms race, where an agent that doesn't fold loses the gain to one that does;
- protocol owners earn rent from every layer.

**The engine turns this into one dial, α (smooth to striated).** α sets friction and how much folding happens. The headline diagnostic is the EBI, nominal volume divided by real welfare. Krier's three-layer "Matryoshka" governance (law, then platform, then individual) filters each trade before it happens.

**The exo-engine is your Exocapitalism position, built as a rival model.** Lift is capital's default behavior, not a setting. Drag is a mode of production. The last mile is bounded but not "more real." It rejects the EBI's real/nominal split outright.

**Later additions patch obvious gaps in the first version:**
- "authentic" welfare, meaning surplus that actually reaches a human;
- a split between productive and parasitic folding;
- a Pigouvian tax on agent-to-agent surplus;
- law as a precondition for trade that can also be captured;
- imperial tracts.

## What's strong

- **The core claim is real.** National accounts can't tell new welfare apart from the same welfare re-priced. Smoothing can lower measured output while raising welfare, so a GDP-steered society will resist it. That point stands up.
- **The epistemics are unusually disciplined.** Every parameter is labelled calibrated, stipulated or speculative. Priors are declared. An adversarial search falsified the repo's own "Baroque kills welfare" claim. The FIRE-share anchor is reported honestly even though the engine does worse than a flat line.
- **The two engines disagree on purpose,** and that disagreement is a sound way to handle deep uncertainty about which model is right.
- **The productive/parasitic split and the authentic-welfare filter are the most economically serious additions.** They're also where an economist would want to start.

## Where an economist would push back

**1. GDP is value added, not transaction volume.** This is the biggest issue. Payments between intermediaries are intermediate consumption, and they net out of GDP. A coffee delivery involving 2,400 micro-transactions adds the coffee's final price to GDP, not 2,400 transactions. Intermediaries add to GDP only by taking a margin, and that margin comes out of the final price.

So the correct version of Bratton's hypothesis isn't "nominal GDP explodes." It's that intermediaries capture a growing share of value added, and the gap between producer and consumer prices widens. That's what financialization actually looked like. The exo-engine's `LastMileWedge` measures exactly this; the EBI doesn't. An EBI of 1,100 describes gross turnover, not anything GDP would show.

**2. Folding has no incentive in the code.** The docs argue folding wins because of rents and the arms race, but nobody in the engine earns anything from folding. `fold.nominal_added` is added to the nominal series and never credited to anyone's wealth. The only exception is when the Pigouvian tax takes a cut. The optional bandit in `engine/core/strategy.py` learns from base-trade wealth only.

So folding is a propensity, roughly α^1.4 × branching × multiplier summed over depth, and the EBI mostly reads those parameters back. `docs/brief/dynamic_mechanisms.md` admits this ("a finding the architecture itself bakes in"; "alpha is exogenous, no basins exist"). It means "both are stable equilibria" isn't something the model can show yet. Calling them equilibria needs agents who choose whether to fold and get paid for it.

**3. There are no prices or money.** Surplus is an exogenous function of the two parties' capabilities and how close their sectors are, split by Nash bargaining. With no price level or money supply, "nominal" is just a count. Nominal growth on its own terms needs either a monetary layer or a price index.

**4. Coase is applied to the wrong problem.** Coase (1960) is about externalities and property rights: with costless bargaining, who starts with the right doesn't matter. The engine models bilateral gains from trade with no property rights and no third parties, so the theorem itself is never tested.

Coase (1937) and Williamson also cut both ways. Cheaper coordination lowers the cost of coordinating inside firms too, so firms can grow as easily as shrink. The IT era gave us both outsourcing and superstar firms. Williamson's other drivers, asset specificity and opportunism, don't go away because agents are cheap. Opportunism is the principal-agent decay in §4 of the brief, which hasn't been built.

**5. Agents aren't households.** Agents don't consume. Whatever they accumulate belongs to whoever owns them. The demand factor handles this for welfare, but agent "wealth" still builds up as if agents had their own budgets. Once you see agents as capital, "production without consumption" is really a question about the capital share and who owns it.

That changes how the Pigouvian tax reads. As built, it's a capital or robot tax, and there's a literature on that (Guerreiro, Rebelo & Teles, "Should Robots Be Taxed?"). The honestly Pigouvian targets are congestion and systemic risk, and the Hawkes folding cascades already model contagion. A tax tied to cascade size, closer to a Tobin tax, would fit the label.

**6. The historical anchor compares unlike things.** It matches the share of trades the governance filters reject against FIRE's share of value added. One is a fraction of trades turned away, the other a fraction of output. A cleaner anchor would be the unit cost of financial intermediation.

## Literature the docs don't use, mostly in your favor

I searched the docs and found none of these cited.

- **Philippon (2015).** The cost of US financial intermediation has stayed around 2% of assets for over a century, despite huge IT gains. That's the closest real-world evidence that cheaper information doesn't shrink intermediaries' cut. It supports Bratton over Krier, and it's the right calibration target.
- **Budish, Cramton & Shim (2015).** High-frequency trading as an arms race. This is the formal version of the repo's "asymmetric counterfactuals" argument.
- **Greenwood & Scharfstein (2013), "The Growth of Finance."** How the rise in finance's share actually broke down, mostly asset management fees and household credit.
- **Malone, Yates & Benjamin (1987).** The original prediction that IT would push activity toward markets. It's useful to see where it came true and where it didn't.
- **Brynjolfsson et al. (2019), GDP-B, and Goodhart's law.** Both back up the measurement argument from the mainstream side.

## What I'd change first

1. **Make folding pay.** Route each layer's margin to whoever created it, and let them choose whether to fold.
2. **Report how much of value added intermediaries capture, alongside the EBI.** That turns the Baroque hypothesis into something you could check against national accounts.
3. **Retarget the Pigouvian tax at cascade size and systemic risk.**

Those three changes would let the artifact show the two regimes as equilibria rather than settings, and test claim (a) of the brief.
