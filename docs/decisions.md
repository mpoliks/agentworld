# Decision log

Decisions about the direction of the project, newest last. The plan's own
decision table is in
[`docs/plans/experiment_generator.md`](plans/experiment_generator.md).

## 2026-12-14

**Turn agentworld into an experiment platform.** Agentworld had been a
parametric visualisation: the α-engine, the exo-engine and a Three.js sphere
sandbox. It becomes an academically serious experiment generator in which
real agents transact.
- **Why:** Marek wants real testing of the environment, not a visualisation exercise.
- **Background:** [economic theory critique](../reports/Economic%20theory%20critique%20of%20the%20legacy%20engines.md) and [research report](../reports/Agentworld%20agent%20economy%20experiments.md).

**Answers to the planning questions:**
- **Audiences:** all four at once: economics, CS and multi-agent ML, complexity and agent-based modelling, theory and STS.
- **Agents:** hybrid. Tens to ~100 real LLM agents per run; a cheaper large-scale simulation only where it is validated against them.
- **Hypotheses in scope:**
  - smooth vs Baroque intermediation;
  - the nominal–real wedge;
  - governance and capture;
  - the Exocapitalism claims.
- **Existing code:** start fresh. The engines are a prototype, not the base.
- **Budget:** under $1,000 in total.
- **Deliverables:** an academic paper, an open platform and a public explorable.
- **Capacity:** a solo, focused sprint of four weeks (Marek plus Claude).
- **Paper headline:** Experiment 3, the Exocapitalism module, covering all four claims:
  - instruction set (tested as substrate invariance);
  - lift, drag and last mile;
  - convex suppression;
  - performativity.
- **Experiments 1 and 2** (intermediation regime map, governance and collusion): instrument checks only for now.
- **Definitions:** `docs/concepts/exocapitalism.md` and `empire.md` are canonical. Marek corrects them before pre-registration.
- **Venues:** a theory journal plus a methods preprint, and a long-form Antikythera / e-flux piece.
- **Code location:** a new package in this repo (`lab/`). The old engines move to `legacy/`.
- **Visual surfaces:** paper figures, a regime atlas, a trace inspector and a public explorable.

**Models: local first.** Marek is wary of paying API prices.
- Default substrates: free agents (zero-intelligence and scripted), plus local open-weight models served by Ollama.
- Hosted arm: TypeSafe's Jev, which Marek reports is orders of magnitude cheaper than Claude Haiku.
- The Claude API is used only if he opts in later.
- Any paid call needs an explicit `--max-usd` cap.

**Hardware: the Lambda Tensorbook runs the models.** Work moves there from the Mac after week 1; see [`plans/tensorbook_handoff.md`](plans/tensorbook_handoff.md).

**Repository: everything in one public repo.** All research material lives in this repo, with one exception: third-party copyrighted documents are linked, not copied.
