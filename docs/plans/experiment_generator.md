# Agentworld Lab: an LLM-agent experiment generator (4-week plan)

Status: draft for Marek's review, 2026-12-14.
Evidence base: [`reports/Agentworld agent economy experiments.md`](../../reports/Agentworld%20agent%20economy%20experiments.md)
and the notes behind it in `research_notes/Agentworld agent economy experiments/`.

## Decisions this plan rests on

| Decision | Choice |
| --- | --- |
| Agents | Hybrid: tens to ~100 real LLM agents per run; a cheap simulation only where it is validated against them |
| Code | Fresh package in this repo; the α-engine, exo-engine and sphere sandbox move to `legacy/` |
| Headline | Experiment 3, the Exocapitalism module: instruction set, lift/drag/last mile, convex suppression, performativity |
| Experiments 1 and 2 | Instrument checks only: replicate known results to validate the platform; the full versions become experiment cards |
| Definitions | `docs/concepts/exocapitalism.md` and `empire.md` are canonical; Marek corrects them before pre-registration |
| Venues | A theory-journal paper (Theory, Culture & Society / Economy and Society class), a methods preprint, and a long-form Antikythera / e-flux piece, all built from one set of runs |
| Models | Claude API (Haiku 5.5 workhorse, Sonnet 5.5 / Opus 5.5 cross-check) plus an open-weight arm |
| Budget | Under $1,000 in model spend |
| Capacity | Marek plus Claude, focused 4-week sprint |
| Visual surfaces | Paper figures, regime atlas, trace inspector, public explorable |

All four Exocapitalism claims in four weeks is tight. The plan stages them so each finished
module is publishable on its own, and names a cut line (below) for when the schedule slips.

## What the platform is

Agentworld Lab generates small economies, populates them with agents of different substrates
(zero-intelligence bots, scripted rules, LLMs from several families), runs them on a
round-synchronous clock, and books every flow on a double-entry ledger tagged by abstraction
layer and function. An **experiment card** declares an environment template, the manipulations,
the populations, the measures and the pre-registered falsifier; the **generator** expands a card
into a design matrix, runs the free baselines first, then spends LLM budget where it is needed.

Design rules carried over from the research, each one a guard against building the conclusion
into the platform:

1. **Roles are chosen, never assigned.** Any agent may register as a broker, claim issuer,
   bundler, verifier or arbitrageur, set its fee, and exit. The literature's blind spot is that
   every LLM market study assigns intermediary roles by prompt.
2. **Principals have private true utilities and costs.** Agents serve principals they cannot see
   in full, so welfare is computed exactly rather than estimated.
3. **Evaluation metrics stay out of every objective.** No agent is rewarded on volume, layer
   count or any ledger metric (Goodhart).
4. **Opposed principals exist.** Last-mile workers can refuse or strike; arbitrageurs and
   suppressors want opposite things. This answers Wark's objection that the book's capital
   acts without antagonism. Without it the platform assumes "capital as autonomous agent"
   instead of testing it.
5. **Every effect has a behaviour-free baseline.** Zero-intelligence and scripted populations
   run on the same institutions. An effect they reproduce is an accounting identity, as
   Itkin showed for EconAgent's Okun's law.
6. **Contamination contrasts.** Each environment also runs with relabelled goods, unfamiliar
   units and non-textbook rules, because LLMs have read about middlemen, pegs and Black-Scholes.
7. **Substrate is a treatment, not a cost setting.** Model family, prompt variant and effort
   level are randomised factors with a reported variance decomposition.

## Architecture

```
agentworld/
├── lab/                        new package (import name: agentworld_lab)
│   ├── core/                   round clock, registry, action schema, RNG streams
│   ├── ledger/                 double-entry books; layer + function tags; embodied flows
│   ├── institutions/           double auction, posted price, batch auction, claims market,
│   │                           peg / spread-limit regime, transparency + identity switches
│   ├── principals/             utility and cost generators; worker capacity and refusal
│   ├── agents/                 one policy interface; ZI-C, scripted, LLM (Claude, open-weight)
│   ├── cards/                  experiment cards (YAML) + schema
│   ├── generator/              card -> design matrix -> run queue; ZI-first budget allocation
│   ├── runner/                 Batch API driver, prompt caching, cost meter, run manifests
│   ├── measures/               Exocapitalism and intermediation metrics (see below)
│   ├── analysis/               TOST equivalence, curvature fits, variance decomposition
│   └── surrogate/              behavioural-clone policies (stretch)
├── viz/                        static web app: atlas, inspector, explorable (Vite + TS)
├── tests/                      new test suite
├── runs/                       Parquet logs + manifests (large files gitignored)
└── legacy/                     engine/, dashboard/, old tests/, outputs/ (still runnable)
```

**Clock.** Round-synchronous. Each round every agent receives a compact, schema-stable
observation (its books, open offers, a short summarised memory) and returns one
schema-validated action. This keeps prompts cacheable and cost linear in rounds, lets one
Batch API request carry a round of every concurrent run at half price, makes batch auctions
native (continuous trading is "process in arrival order within the round"), and makes runs
replayable from their logs.

**LLM adapter.** One interface, two backends.

- **Claude backend.** Use Haiku 5.5 by default, with effort fixed per arm and recorded in the manifest. Thinking is on by default on Haiku 5.5 and bills as output, so effort is a cost lever and a treatment.
- **Determinism.** Current Claude models reject non-default temperature and top_p, so Claude runs are stochastic draws. Replicate them across seeds and never treat them as bit-reproducible trajectories.
- **Open-weight backend.** Pin weights by hash, through a hosted API or a rented GPU (decide in week 1). It provides the replicate arm that others can re-run exactly.
- **Structured output.** Actions come back through structured outputs, and parse failures are logged and counted as a measure.

**Logging.** Every prompt, response, parse failure and ledger entry goes to Parquet. Each run also gets a manifest recording:
- model ID or weights hash, and effort level;
- engine, prompt-template and environment hashes;
- seed;
- tokens and dollars.

The published cost ledger is itself a contribution, since almost no paper in this area reports one.

## The headline: Experiment 3, the Exocapitalism module

Definitions follow `docs/concepts/exocapitalism.md`. Each module reports results under two names: the operational one, so economists can judge the measurement, and the theory term, so theorists can see what the operation dropped.

### 3A. Instruction set: substrate invariance

**Claim (canonical doc).** "Capital as an instruction set nested inside abstraction itself": any sufficiently capable substrate will find and execute it.

**Protocol.** Run three institutions:
- a double auction;
- a posted-price market with open intermediary entry;
- the claims market from 3B, reused.

**Populations.**
- ZI-C (budget-constrained random agents);
- a scripted markup rule;
- Haiku 5.5;
- one open-weight family;
- a 50/50 mix;
- a small Sonnet 5.5 slice.

**Measures.**
- allocative efficiency;
- price convergence;
- profit share by role;
- concentration (HHI);
- share of value captured by self-registered intermediaries.

**Test.** Equivalence via two one-sided tests (TOST), with margins pre-registered before any LLM run. Add a longitudinal check of whether different substrates converge over rounds.

**Supports the claim if** outcome distributions are equivalent across substrates within the margins.

**Weakens it if** substrate systematically changes who captures value.

**Gode and Sunder are the precedent.** Zero-intelligence traders reach near-full efficiency in a double auction, so the institution, not the trader, does the work. The test is whether that holds for value *capture*, not just efficiency.

**What the translation loses.** "Capital programs its substrate" is a claim about time scales no run covers.

### 3B. Lift, drag and last mile

**Environment.** A last-mile layer and K = 4 abstraction layers above it.
- **Last-mile workers** deliver real goods under a hard per-round capacity cap. They can refuse jobs below a reservation wage or coordinate a strike.
- **Layer 1** is claims on deliveries. Layers 2 to K are claims on claims: bundles, tranches and indexes, which any agent may issue.
- **Drag:** a claim becomes tradeable only after legibility work. That is a paid schema, audit or identity step whose price is the drag manipulation.
- **Consumers** are principals with private utility for delivered goods only.

**Manipulations.**
- drag price (four levels);
- abstraction channels open versus closed (the closed arm is the endocapitalist control);
- a last-mile capacity shock of −65% mid-run, mirroring the old `last_mile_revolt`;
- worker refusal on or off.

**Measures.** All are computed from the ledger, keeping the exo-engine's vocabulary:
- value captured by layer;
- ReferentDistance (mean abstraction layer of nominal value);
- ExoCirculation (lifted volume / last-mile real throughput);
- LastMileWedge (consumer price / worker pay);
- drag share (spend on legibility work);
- last-mile real throughput.

**Predictions** (from the doc's own claims, written as falsifiable statements):
- P1: with channels open, capture migrates upward over rounds; ReferentDistance rises while last-mile throughput stays at its cap.
- P2: legibility work raises upper-layer capture rather than only adding cost ("drag is a mode of production"). Against it stands the anxiety-dampener alternative, in which drag consumes welfare without enabling lift.
- P3: after the capacity shock, lifted volume falls less than proportionally and the wedge widens (decoupling).
- P4: worker refusal narrows the wedge. If it doesn't, the exo position's "no antagonism" reading survives.

**What the translation loses.** "Escape from the physical" becomes position in a bookkeeping hierarchy. Bodies, risk and labour law are absent; refusal restores only a little of that.

### 3C. Convex suppression

**Claim (canonical doc and `engine/exo/differential.py`).** Suppression cost ∝ σ^k with k > 1, rising toward the "Combine state". New markets spawn in proportion to variance × (1 − saturation) × (1 − σ).

**Environment.**
- two venues, or polities, trading the same good;
- a suppressor agent (a peg, a spread limit or a ban on new instruments) with a reserve budget;
- arbitrageur agents, plus agents free to invent new instruments that route around the limit.

**Manipulations.**
- target suppression σ on a five-level grid, from a loose band to a hard peg with an instrument ban;
- arbitrageur capital at two levels.

**Measures.**
- reserves spent plus welfare lost per round, against σ;
- new instruments created per round;
- LastMileWedge.

**Test.** Fit cost = a·σ^k on log–log axes, with the pre-registered prediction k > 1. Report the second differences directly as well.

**Falsified if** k ≤ 1 with its confidence interval excluding 1, or if new-instrument creation doesn't fall with σ.

**Secondary.** The old exo-engine found the wedge highest in the Combine state. Check whether that reappears.

**What the translation loses.** The exponent depends on the arbitrageur capital the designer supplies. Report it as conditional on that.

### 3D. Performativity

**Protocol.** A market for a contingent claim, with three conditions:
- no pricing model;
- a pricing model available as a tool agents may call;
- platform forecasts injected into every observation.

Run a shock, then remove it.

**Measures.** Residuals against the model over rounds, and persistence of a post-shock skew.

**Prediction (MacKenzie).** Prices converge to the model only when agents use it (Barnesian performativity), and a skew persists after the shock (counterperformativity).

**Contamination contrast.** A relabelled, non-Black-Scholes model that agents cannot have read about.

### Cut line

If week 2 ends behind schedule:
1. 3D becomes a platform experiment card and a section of the long-form piece. It is the most separable module, and the theory paper can stand on 3A to 3C.
2. 3C's grid shrinks to three levels.
3. 3A drops the posted-price institution.

3B is never cut: it is the core of the theory paper.

## Instrument checks (minimal Experiments 1 and 2)

These run in week 1 and 2 on the same engine and must pass before any headline run counts:

| Check | Target | Pass condition |
| --- | --- | --- |
| ZI double auction | Gode-Sunder efficiency | ZI-C efficiency in the published high band |
| First-proposal bias | Magentic Marketplace | Haiku buyers over-select the first proposal |
| Duopoly pricing | Fish, Gonczarowski & Shorrer | Haiku sellers price above Bertrand-Nash without instruction |
| Ledger identities | Accounting | Books balance every round; gross volume rises with each hop while final spend is unchanged |

If an LLM check fails to replicate, that is still a reportable result, but the cause has to be
understood before any headline run.

## Validity protocol

- **Pre-registration** goes to an external timestamped registry (OSF) at the end of week 2, before any confirmatory LLM run. It covers hypotheses, margins, falsifiers, the model × prompt × effort design and the analysis code.
- **Documentation** follows ODD plus the ODD+LLM blocks: prompt assembly, memory serialisation, parser, retry policy, model snapshot.
- **Required runs for every confirmatory claim:**
  - zero-intelligence and scripted baselines;
  - relabelled contrast runs;
  - at least two model families;
  - seed replicates;
  - one ablation removing the claimed mechanism.
- **An effect seen in a single model family** is reported as configuration-specific.
- **Surrogate scaling** (behavioural clones validated at held-out population sizes) is a stretch goal. No large-N claim ships without it.

## Budget (model spend)

These are estimates from current Anthropic list prices: Haiku 5.5 at $0.10/$0.50 per million tokens for prompts up to 100K, Sonnet 5.5 at $2/$10, Opus 5.5 at $4/$20, and Batches at 50% off. The working assumption is about 2,000 input and 150 output tokens per agent-round, before thinking tokens.

Week 1 measures real per-step token use, including thinking at the chosen effort, and this table is re-cut before week 3.

| Line | Models | Estimate |
| --- | --- | --- |
| Week-1 pilots and instrument checks | Haiku, open-weight | $50 |
| 3A substrate invariance | Haiku, open-weight, small Sonnet slice | $120 |
| 3B lift / drag / last mile | Haiku | $250 |
| 3C convex suppression | Haiku | $100 |
| 3D performativity | Haiku | $70 |
| Frontier cross-check (about 10% of cells) | Sonnet 5.5, Opus 5.5 | $150 |
| Open-weight arm | Hosted API or rented GPU | $60 (price in week 1) |
| Reserve | | $200 |
| **Total** | | **$1,000** |

Zero-intelligence and scripted runs cost nothing, so every card's full grid runs there first, and LLM spend goes only to the cells the pre-registration needs.

## Visualisation

All four surfaces read the same Parquet run store, exported to Arrow or JSON. Every figure carries its run ID and seed in the URL, so any figure in the papers links to the exact run behind it.

**1. Paper figures** (Python, matplotlib):
- 3A: a forest plot of equivalence tests by substrate and measure, with the margins drawn.
- 3B: stacked area of value captured by layer over rounds; ReferentDistance against last-mile throughput; the wedge before and after the shock.
- 3C: log–log suppression cost against σ with the fitted exponent and its interval, and new instruments against σ.
- 3D: residual paths by condition through the shock.

Uncertainty is shown with fan charts and quantile dotplots, not bare means.

**2. Regime atlas** (researchers):
- a grid over each card's manipulations, with colour for the outcome and transparency for seed variance;
- LLM-run points overlaid on the cheap baseline surface;
- a click opens the runs in the inspector.

**3. Trace inspector** (debugging and qualitative evidence). Built first, in week 1, because development needs it. It shows:
- a round scrubber;
- a ledger Sankey from last mile up through the layers, with node width equal to retained value;
- a transaction graph;
- each agent's observation, reasoning summary and action side by side;
- a filter by role or substrate.

**4. Public explorable** (Parable of the Polygons pattern). Four short chapters, one per claim. Each replays a real logged run, lets the reader flip one switch (close the abstraction channels, raise drag, peg the spread, hand agents the model), and shows what changes, with hypothetical outcome plots for uncertainty.

The 3D sphere returns as the hero view with a new meaning:
- the last mile is the surface;
- abstraction layers are concentric shells above it;
- value visibly lifts away from the ground as the run proceeds.

The long-form Antikythera / e-flux piece embeds the explorable's chapters.

## Schedule

**Week 1: engine and instruments**
- Commit the pending repo reorganisation, move the old code to `legacy/`, and scaffold `lab/`.
- Build the round clock, registry, ledger with identity tests, and double auction.
- Build the ZI-C and scripted agents, and the LLM adapter (Haiku plus open-weight) with the cost meter and manifests.
- Write the trace inspector v0.
- Run the ZI double-auction check and LLM pilots to measure tokens per step, then re-cut the budget.

**Week 2: environments, generator, pre-registration**
- Build the claims and layer environment (3B), the suppression environment (3C) and the performativity environment (3D).
- Write the experiment-card schema and generator, and run every card's full grid on ZI and scripted populations.
- Run the first-proposal and duopoly instrument checks with Haiku.
- Write the ODD+LLM document and file the pre-registration on OSF.
- Apply the cut-line decision at the end of the week.

**Week 3: confirmatory runs**
- Run the batched Haiku grids for 3A to 3D, plus the open-weight replicates, the frontier cross-check and the relabelled contrasts.
- Build the regime atlas and the paper-figure pipeline.

**Week 4: analysis and release**
- Run the pre-registered analyses and deviations log.
- Draft the methods preprint (complete) and the theory paper.
- Write the explorable chapters and the long-form outline.
- Tag platform v0.1 with the run archive, cards and cost ledger.

## What Marek needs to supply

1. **Corrections** to `docs/concepts/exocapitalism.md` (and `empire.md`), now the canonical definitions. They should land before the week-2 pre-registration. The research could not check them against the book's text.
2. **API access:** Anthropic credentials on this machine (`ant auth login`, or `ANTHROPIC_API_KEY`).
3. **The open-weight route:** a hosted API account or a rented GPU, decided in week 1 once pilot token counts are known.
4. **An OSF account** for pre-registration.
5. **A decision on the uncommitted reorganisation** on the `repo-organize` branch. Commit it, since this plan assumes its `tests/` layout.

## Risks

- **Schedule:** four claims in four weeks is the main risk. The cut line handles it.
- **Cost:** Haiku 5.5's thinking tokens may push per-step cost well above the estimate. Week-1 pilots measure it, and effort becomes an explicit factor.
- **Small open models add their own biases,** such as position effects and role confusion. Model mix is a treatment, and no claim rests on one family.
- **Textbook recitation:** LLMs may reproduce what they have read about finance. The relabelled contrasts are mandatory.
- **Performativity of the platform itself:** dashboards and published sweeps can leak into future prompts and training data. Log what each agent could see.
