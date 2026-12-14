# Experiment Generation, LLM-Agent Infrastructure, and Visualization for Agent-Economy Simulations

Scope: (1) automatic generation and search over environments and experiments, (2) infrastructure for running tens to hundreds of LLM agents reproducibly and affordably, with a cheaper calibrated large-scale simulation behind them, (3) visualization and interactive exploration for economists, ML researchers, complexity scientists, theorists, and the public, (4) exemplars of high-quality economic visualization.

Sourcing note: items marked "(not re-verified this session)" are canonical references cited from prior knowledge with their standard URLs. They are well established, but I did not fetch them during this research pass. Everything else was found through searches run in this session. Several search summaries came from search-engine snippets rather than full-text reads. Those places are flagged.

---

## Q1. Environment and experiment generation: open-endedness, LLM-generated environments, automated science, BO/active learning, adversarial search, design of experiments, emulators, SBI

### Takeaway
Agentworld's "experiment generator" has three layers, and each has mature prior art. (a) Open-endedness work (POET, PAIRED, ACCEL, OMNI-EPIC, Genie) shows how to keep producing environments that are novel and still informative. (b) LLM "scientist" systems (AI Scientist v2, Manning/Zhu/Horton "Automated Social Science") show how to propose hypotheses and wire them into runnable experiments, using structural causal models as the contract between them. (c) Classical design of computer experiments (Latin hypercube and Sobol designs, GP emulators, history matching, Ax/BoTorch, neural SBI via `sbi`) decides where in parameter space to spend expensive LLM runs and how to calibrate the cheap simulation. Generation and red-teaming work that targets economic or multi-agent environments specifically is still thin. GENSTRAT, a generator of strategic games, is the closest example.

### Cited Findings

**Open-endedness and unsupervised environment design (UED)**
- POET (Paired Open-Ended Trailblazer) co-evolves environments and the agents that solve them. It transfers agents between environments, which builds an open-ended curriculum. — [Wang et al. 2019, arXiv:1901.01753](https://arxiv.org/abs/1901.01753) (not re-verified this session)
- PAIRED frames environment design as a game between an adversary, a protagonist, and an antagonist. The adversary is rewarded by *regret*, the gap between antagonist and protagonist performance, so it generates environments that are solvable but hard. — [Dennis et al. 2020, arXiv:2012.02096](https://arxiv.org/abs/2012.02096) (not re-verified this session)
- ACCEL edits previously high-regret levels with small mutations instead of generating from scratch, combined with prioritized level replay. — [Parker-Holder et al. 2022, arXiv:2203.01302](https://arxiv.org/abs/2203.01302) (not re-verified this session)
- OMNI-EPIC (Faldor, Zhang, Cully, Clune; ICLR 2025) uses foundation models to *write code* for the next environment and task, including reward functions. It selects tasks that are "learnable" (neither too easy nor too hard) and "interesting" according to a model of human notions of interestingness. It is restricted to PyBullet in the paper, but the authors argue that because Python is Turing complete, it could in principle create any computable environment. — [arXiv:2405.15568](https://arxiv.org/abs/2405.15568); [ICLR 2025 poster](https://iclr.cc/virtual/2025/poster/29279)
- OMNI (the predecessor) uses an LLM as a model of interestingness to filter which tasks are worth learning. — [Zhang et al. 2023, arXiv:2306.01711](https://arxiv.org/abs/2306.01711) (not re-verified this session)
- Genie 3 (Google DeepMind, Aug 2025) generates interactive 3D environments from text prompts at 720p and 24 fps. It stays consistent for "several minutes" and keeps about one minute of visual memory. It supports "promptable world events", meaning text edits mid-session. DeepMind positions it as an unlimited curriculum for training agents. Multi-agent interaction is listed as an open problem, and it was released as a limited research preview. — [DeepMind blog](https://deepmind.google/discover/blog/genie-3-a-new-frontier-for-world-models/); [TechCrunch](https://techcrunch.com/2025/08/05/deepmind-reveals-genie-3-a-world-model-that-could-be-the-key-to-reaching-agi)

**LLM-generated games and economic environments**
- GENSTRAT (Google Research) uses an LLM to generate a pool of 2,000 strategic games. It samples 50 of them as a benchmark and runs a tournament of nine LLMs with more than 36,000 matches, on the argument that static benchmarks saturate. — [Google Research publication page](https://research.google/pubs/genstrat-toward-a-science-of-strategic-reasoning-in-large-language-models/) (read via search snippet only)
- GLEE is a benchmark of two-player, sequential, language-based economic games: bargaining, negotiation, and persuasion families with consistent parameterization. It reports self-gain, efficiency, and fairness metrics. — [arXiv:2410.05254](https://arxiv.org/abs/2410.05254)
- EcoGym (Feb 2026) is a long-horizon economic benchmark with Vending, Freelance, and Operation environments. It reports that no single model dominates across scenarios. — [arXiv:2602.09514](https://arxiv.org/html/2602.09514v1)
- Magentic Marketplace (Microsoft Research, Oct 2025) is an open-source simulator of two-sided agentic markets, with consumer and business agents that discover, communicate, and transact. It ships fully synthetic data and experiment templates. Findings: frontier models do well in ideal settings but degrade at scale, there is a large welfare gap between frontier and open-weight models, and agents are vulnerable to basic persuasion and manipulation. Code: github.com/microsoft/multi-agent-marketplace. — [arXiv:2510.25779](https://arxiv.org/abs/2510.25779); [MSR publication page](https://microsoft.com/en-us/research/publication/magentic-marketplace-an-open-source-environment-for-studying-agentic-markets/); [InfoQ](https://infoq.com/news/2025/11/magentic-marketplace-microsoft)

**Automated scientific discovery / "AI scientist"**
- AI Scientist v2 (Sakana) is an end-to-end system covering hypothesis, experiment design and execution, analysis, visualization, and manuscript. It replaced v1's human-coded templates with *agentic tree search* run by an "Experiment Progress manager". Configuration uses `num_workers` (parallel paths) and `steps` (maximum nodes). It produced a workshop paper that passed peer review. The ICLR 2025 workshop listing says it struggles with genuinely novel, high-impact hypotheses. — [arXiv:2504.08066](https://arxiv.org/abs/2504.08066); [GitHub SakanaAI/AI-Scientist-v2](https://github.com/sakanaai/ai-scientist-v2)
- "Automated Social Science: Language Models as Scientist and Subjects" (Manning, Zhu, Horton; NBER w32381, 2024) uses *structural causal models* (SCMs) to state hypotheses, build LLM agents, design experiments, and pre-plan the analysis. It was tested on negotiation, bail hearing, job interview, and auction scenarios. Key result: LLMs predict the *signs* of effects but not their *magnitudes*. Direct elicitation does not recover what the simulations reveal, though conditioning on the fitted SCM greatly improves predictions. In the auction, simulation results matched auction theory but elicited price predictions were inaccurate. — [NBER w32381](https://www.nber.org/papers/w32381); [arXiv:2404.11794](https://arxiv.org/abs/2404.11794)
- "Homo silicus" (Horton et al.) treats LLMs as implicit computational models of humans that can be given endowments, information, and preferences. It cautions that each Homo silicus is a flawed model whose answers can be far from rational. — [arXiv:2301.07543](https://arxiv.org/abs/2301.07543); [NBER w31122](https://www.nber.org/papers/w31122)
- EDSL (Expected Parrot) is an open-source Python DSL for running LLM "surveys" and experiments across many models and agent personas, locally or on Expected Parrot's server. — [GitHub expectedparrot/edsl](https://github.com/expectedparrot/edsl)

**Adversarial and quality-diversity scenario search**
- Rainbow Teaming casts adversarial prompt generation as quality-diversity search on MAP-Elites. Hand-defined feature axes (for example, risk category and attack style) form an archive grid, a Mutator LLM proposes candidates, and a Judge LLM compares them against archive elites. — [Samvelyan et al. 2024, arXiv:2402.16822](https://arxiv.org/abs/2402.16822); [NeurIPS 2024 paper](https://proceedings.neurips.cc/paper_files/paper/2024/file/8147a43d030b43a01020774ae1d3e3bb-Paper-Conference.pdf)
- RainbowPlus replaces single-elite cells with multi-individual containers to increase diversity. — [arXiv:2504.15047](https://arxiv.org/abs/2504.15047)
- I found no published QD or MAP-Elites scenario search aimed specifically at *multi-agent economic* environments (see Gaps).

**Design of experiments, emulators, Bayesian optimization, SBI**
- A University of Exeter tutorial (2024) covers UQ for ABMs using wolf-sheep predation. Topics: stochastic (heteroskedastic) GP emulators, classification for regions where the model fails, sequential design, and history matching. It shows that noiseless GPs are unsuitable because intrinsic variance is not constant across inputs. — [arXiv:2409.16776](https://arxiv.org/html/2409.16776v1)
- History matching works in waves: fit a GP, rule out "implausible" regions by the standardized distance between observations and the emulator mean, then resample from what remains. O'Gara et al. (Epidemics, 2025) calibrated the Covasim ABM with history matching, heteroskedastic GPs, and ABC, and ruled out more than 99% of parameter space in 4 waves. — [Exeter/Hutton slides](https://EXASCALE.HUTTON.AC.UK/sites/exascale.hutton.ac.uk/files/inline-files/ABMslidesLMK.pdf); [Epidemics 2025 (DOAJ)](https://doaj.org/article/73f91b9deb3d4be28df578cc192bbe6f)
- History matching with probabilistic emulators and active learning: [arXiv:2004.07878](https://arxiv.org/pdf/2004.07878)
- A 2026 crime-policy ABM paper computes Sobol indices *on a validated emulator* rather than on raw simulation runs, and uses emulators downstream only if they pass validation tests. — [arXiv:2610.03895](https://arxiv.org/pdf/2610.03895)
- Ax 1.0 (Meta, released Nov 18, 2025; paper at AutoML 2025) is an MIT-licensed adaptive experimentation platform. It supports Bayesian optimization (via BoTorch) and bandits. PyPI mirrors show versions up to 1.3.1 (June 2026). — [Meta Engineering blog](https://engineering.fb.com/2025/11/18/open-source/efficient-optimization-ax-open-platform-adaptive-experimentation/); [PMLR v293](https://proceedings.mlr.press/v293/olson25a.html); [PyPI ax-platform](https://pypi.org/project/ax-platform)
- `sbi` ("sbi reloaded", 2024) is a PyTorch toolkit for neural simulation-based inference: NPE, NLE, and NRE with sequential variants. Diagnostics include simulation-based calibration (SBC), expected coverage, local C2ST, and TARP. It works with any offline simulator. — [arXiv:2411.17337](https://arxiv.org/abs/2411.17337); GitHub sbi-dev/sbi
- Dyer et al. calibrate economic ABMs to graph-structured microdata with neural posterior estimation over temporal GNN embeddings (code: `sbi4abm`). Their benchmarking found that neural black-box SBI gives state-of-the-art ABM calibration. — [arXiv:2206.07570](https://arxiv.org/abs/2206.07570)
- 2025 to 2026 follow-ups: an ICCS 2025 comparison of NPE and NRE against ABC for ABMs ([ICCS paper](https://www.iccs-meeting.org/archive/iccs2025/papers/159080233.pdf)), and a double-flow NPE aimed at reducing simulation cost for ABMs ([arXiv:2610.35442](https://arxiv.org/pdf/2610.35442)).
- Standard DoE and sensitivity libraries: SALib provides Sobol, Morris, and FAST, with Saltelli and LHS samplers ([SALib docs](https://salib.readthedocs.io)). Emukit provides GP emulation, experimental design, and BO ([GitHub EmuKit/emukit](https://github.com/EmuKit/emukit)). SciPy `scipy.stats.qmc` provides Sobol and LHS sequences. (All three not re-verified this session.)

**Hybrid LLM / cheap simulation (directly relevant to "cheap simulation calibrated from LLM agents")**
- In LLM archetypes (AgentTorch, MIT; AAMAS 2025), the system clusters agents into representative types and queries the LLM once per archetype rather than per agent. This keeps an 8.4M-agent NYC simulation feasible and improves calibration, but it may lose individual heterogeneity. The authors also flag LLM data contamination. — [arXiv:2409.10568](https://arxiv.org/abs/2409.10568); [AAMAS 2025 PDF](https://aamas.csc.liv.ac.uk/Proceedings/aamas2025/pdfs/p500.pdf)
- "Large Population Models" (Chopra 2025) frames LPMs as the next step after ABMs and notes that prior LLM-agent work is limited to roughly 25 to 1,000 agents. — [arXiv:2507.09901](https://arxiv.org/html/2507.09901v1)

### Inferences
- A defensible pipeline for agentworld has four stages. (1) An LLM "theorist" writes each hypothesis as an SCM or DAG over agentworld's quantities (intermediation depth, nominal-real welfare gap, capture, layer decoupling), following Manning/Zhu/Horton. (2) An environment generator in the OMNI-EPIC style writes a market or economy *as code* against a fixed agentworld environment API, filtered by "learnability" (outcomes neither degenerate nor saturated) and an interestingness model. (3) A DoE or BO layer (Ax/BoTorch, or LHS/Sobol plus a heteroskedastic GP) picks which configurations get expensive LLM runs. (4) `sbi` and history matching calibrate the cheap parametric simulation against the LLM-run ensemble. The Q1 sources support each stage, but none of them chains all four.
- PAIRED/ACCEL-style *regret* maps naturally onto agentworld. "Regret" could be the gap between the welfare an LLM-agent economy achieves and a mechanism-design benchmark, or the gap between nominal and real welfare. An adversary would then search for environments where AI agents multiply intermediation or open the welfare gap the most. This is an adaptation, not something found in the literature.
- MAP-Elites (Rainbow Teaming) gives a concrete way to produce a *diverse atlas* of economies rather than one optimum. The behavior descriptors could be intermediation depth and concentration (HHI), with fitness set to welfare gap or capture. The archive grid then doubles as a visualization, a "basin map" of regimes.
- The sign-vs-magnitude result (Manning et al.) suggests that the cheap simulation should be validated against LLM runs on *magnitudes*, not just directions.
- Magentic Marketplace and GLEE are the nearest existing substrates to fork or benchmark against. Magentic's frontier-vs-open-weight welfare gap is directly relevant if agentworld runs open-weight models for cost reasons.

### Gaps
- No published work found on QD or adversarial scenario search over *multi-agent economic* environments specifically.
- No method found that formally "distills" LLM-agent behavior into a calibrated rule-based surrogate, beyond LLM archetypes. The searches turned up only adjacent conceptual papers ([arXiv:2311.06330](https://arxiv.org/pdf/2311.06330), [arXiv:2412.06681](https://arxiv.org/pdf/2412.06681)).
- GENSTRAT's generation procedure (how games are specified and validated) was not read in full text.
- The release status of OMNI-EPIC code was not checked.
- AI Scientist v1 ([arXiv:2408.06292](https://arxiv.org/abs/2408.06292)), Agent Laboratory, and AlphaEvolve-style program search were not re-checked this session.

---

## Q2. Infrastructure: frameworks for many LLM agents, batching/caching, serving, cost, tracing standards, reproducibility

### Takeaway
At the target scale of tens to hundreds of real LLM agents, framework choice matters less than three engineering decisions: (a) self-host open-weight models on vLLM or SGLang with prefix caching, because agent prompts share long system and tool prefixes; (b) log every call as OpenTelemetry GenAI spans into a trace store you can query; (c) pin model weights, engine version, and sampling seeds, and turn on batch-invariant inference when bitwise reproducibility matters. Concordia v2, AgentTorch, OASIS, AgentScope, and AgentSociety show the range of design choices. For *economic transactions*, the Concordia "game master" pattern and Magentic Marketplace's marketplace protocol are the most reusable.

### Cited Findings

**Frameworks for LLM-agent societies**
- Concordia (Google DeepMind) is a library for generative ABMs. Agents act, and a "Game Master" (borrowed from tabletop RPGs) checks plausibility and resolves effects in the environment. v2.0 (Aug 2025, after the NeurIPS 2024 Concordia Contest) makes game masters entities and clocks optional. It adds "prefabs", an "engine" for agent and game-master interaction, and serialization and checkpointing. PyPI: `gdm-concordia`. — [GitHub google-deepmind/concordia](https://github.com/google-deepmind/concordia); [v2 tech report arXiv:2507.08892](https://arxiv.org/abs/2507.08892); [Cooperative AI note](https://www.cooperativeai.com/post/google-deepmind-releases-concordia-library-v2-0); [original arXiv:2312.03664](https://arxiv.org/abs/2312.03664)
- AgentTorch (MIT Media Lab) is a differentiable, GPU-tensorized ABM framework that composes with LLMs through archetypes. Install with `pip install agent-torch`, v0.4.0 recommended. — [Docs](https://agenttorch.github.io/AgentTorch); [PyPI](https://pypi.org/project/agent-torch/)
- OASIS (CAMEL-AI) simulates X and Reddit-like social media with up to 1M agents. It mixes LLM agents and rule-based agents, and replicates polarization and herd effects. Apache-2.0; PyPI `camel-oasis`. — [arXiv:2411.11581](https://arxiv.org/abs/2411.11581); [GitHub camel-ai/oasis](https://github.com/camel-ai/oasis)
- AgentScope's large-scale paper uses an actor-model distributed runtime with agent-level parallelism. It reports 1M agents on 4 devices, roughly linear speedup with more devices, and a web manager for launching and monitoring agents. These are the authors' own claims, with no independent replication found. — [arXiv:2407.17789](https://arxiv.org/abs/2407.17789); GitHub modelscope/agentscope (`examples/paper_large_scale_simulation`)
- AgentSociety (Tsinghua FIB lab) runs more than 10k agents with about 5M interactions in urban, social, and *economic* spaces covering employment and consumption. It reproduces UBI effects, polarization, and hurricane shocks. The ACL 2025 industry version reports 30k agents faster than wall-clock on 24 A800 GPUs. — [arXiv:2502.08691](https://arxiv.org/abs/2502.08691); [ACL 2025 industry](https://aclanthology.org/2025.acl-industry.94); GitHub tsinghua-fib-lab/agentsociety
- Magentic Marketplace (see Q1) supplies a ready-made consumer-business transaction protocol and experiment templates. — [arXiv:2510.25779](https://arxiv.org/abs/2510.25779)
- General orchestration frameworks (AutoGen, LangGraph, CAMEL) suit workflow-style agents, not agents placed in a shared environment. The simulation-specific libraries above provide environment, clock, and checkpoint abstractions that these lack. (Inference from the framework descriptions above; no head-to-head comparison found.)

**Serving, batching, caching**
- The SGLang paper reports up to 6.4x throughput and 3.7x lower latency from RadixAttention, which shares KV cache across prompts with common prefixes. The comparison was against an *older* vLLM. — [arXiv:2312.07104](https://arxiv.org/abs/2312.07104)
- A 2026 controlled evaluation argues that default-vs-default vLLM/SGLang comparisons change cache and scheduler together, so headline gaps are an *upper bound* on the cache effect. vLLM V1 now enables chunked prefill by default. — [arXiv:2611.05991](https://arxiv.org/pdf/2611.05991)
- vLLM has Automatic Prefix Caching (`--enable-prefix-caching`). A 2026 vendor blog reports the SGLang advantage narrows to roughly 15 to 18% on an 80% shared-prefix workload with APC enabled (vendor source; treat with caution). — [Spheron blog](https://www.spheron.network/blog/vllm-vs-sglang-2026/); [Red Hat Developer, Oct 2026](https://developers.redhat.com/articles/2026/10/14/vllm-vs-sglang-choosing-the-right-inference-engine-for-your-workload)
- In multi-agent interleaving, a radix tree can fragment cached state across agents and lower hit rates. — [arXiv:2605.26289](https://arxiv.org/pdf/2605.26289)

**Cost per agent-step (data points)**
- About 5,560 tokens per agent per step in an LLM-agent community study: 1.32B tokens over 1.14M requests, about $37 total for 312 runs under GPT-4o pricing (as reported). — [arXiv:2604.05339](https://arxiv.org/pdf/2604.05339) (search snippet)
- 10,000 lifetime trajectories used about 320M tokens and cost about $1,900 on the Gemini API, roughly $0.19 per agent. — [arXiv:2512.18803](https://arxiv.org/pdf/2512.18803) (search snippet)
- One generative-agent game reported that GPT-4 would have cost about $5,400 for just a four-player version, because accumulated context is re-billed every turn. — [arXiv:2403.18230](https://arxiv.org/pdf/2403.18230) (search snippet)
- A 2026 urban simulation reports that cost grows roughly linearly with population and that calibration on a subset of agents cost about $248. — [CityReal arXiv:2608.16897](https://arxiv.org/pdf/2608.16897) (search snippet; per-1,000-agent figure not visible)

**Tracing and logging standards**
- OpenTelemetry GenAI semantic conventions define agent spans (`create_agent`, `invoke_agent`) on top of the general GenAI client spans. Status is *Development*. Instrumentations on v1.36.0 or earlier keep old behavior unless `OTEL_SEMCONV_STABILITY_OPT_IN=gen_ai_latest_experimental` is set. The spec lives in the `semantic-conventions-genai` repo (v1.43.0 references). — [OTel agent spans spec](https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-agent-spans/index.md); [GitHub source](https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/gen-ai-agent-spans.md)
- Datadog LLM Observability ingests OTel 1.37+ GenAI spans and OpenInference conventions. OpenLLMetry proposes extra (non-official) session, team, and workflow spans. — [Datadog docs](https://docs.datadoghq.com/llm_observability/instrument/otel_instrumentation.md); [OpenLLMetry issue](https://github.com/traceloop/openllmetry/issues/3460)
- Inspect AI (UK AISI) is an eval framework with Docker sandboxes, agent primitives, and a log viewer (`inspect view`) for per-sample messages and scores. `inspect log` queries and converts logs. — [inspect.aisi.org.uk](https://inspect.aisi.org.uk); [Log viewer docs](https://inspect.aisi.org.uk/log-viewer.html)
- Open-source LLM trace stores that accept OTel/OpenInference: Langfuse ([langfuse.com](https://langfuse.com)), Arize Phoenix ([github.com/Arize-ai/phoenix](https://github.com/Arize-ai/phoenix)), and MLflow Tracing ([mlflow.org](https://mlflow.org)). (Not re-verified this session.)

**Reproducibility**
- Thinking Machines Lab ("Defeating Nondeterminism in LLM Inference", Sep 2025) argues that the main source of nondeterminism is *batch-size variation under load* (no batch invariance), not floating-point concurrency alone. The batch-invariant kernels (`thinking-machines-lab/batch_invariant_ops`) took Qwen3-235B from 80 unique completions in 1,000 temperature-0 runs to 1. Reported overhead on Qwen3-8B: 26s with default vLLM vs 42s in deterministic mode. A practitioner reports a vLLM `VLLM_BATCH_INVARIANT=1` flag (not confirmed in official docs). — [Simon Willison summary](https://simonwillison.net/2025/Sep/11/defeating-nondeterminism); [OpenAI community thread](https://community.openai.com/t/defeating-nondeterminism-in-llm-inference/1358623); [Medium practitioner post](https://medium.com/@siddhantg314/defeating-nondeterminism-in-llm-inference-in-practice-38a7dd1e4112)
- Concordia v2 adds serialization and checkpointing. Mesa 3.4 (Dec 2025) improved batch-run reproducibility. — [Cooperative AI](https://www.cooperativeai.com/post/google-deepmind-releases-concordia-library-v2-0); [Mesa releases](https://science.ecosyste.ms/projects/239/releases)

**Trace inspection at scale**
- Docent (Transluce) analyzes agent transcripts: rubric-based per-transcript analysis, clustering, and a natural-language "Docent Agent" whose reports cite runs. In one case, finding missing packages raised GPT-4o on InterCode from 68.6% to 78%. — [Transluce docs](https://docs.transluce.org/); [LessWrong launch post](https://www.lesswrong.com/posts/Mj276hooL3Mncs3uv/analyzing-long-agent-transcripts-docent)

### Inferences
- Recommended stack: Concordia v2 game-master pattern, or a thin custom environment modeled on Magentic Marketplace's protocol, for the agent economy. vLLM (or SGLang) with prefix caching, plus batch-invariant mode for "golden" replicate runs. OTel GenAI spans exported to Langfuse or Phoenix (or a ClickHouse/Parquet store) with experiment and environment IDs as span attributes. Inspect-style logs or Docent for qualitative review. Ax for experiment scheduling. Every run should carry a manifest with model weights hash, engine version, sampling params, seed, environment-code hash (generated environments are code), and prompt template versions.
- Cost model: at about 5k tokens per agent-step, 100 agents x 200 steps is about 100M tokens per run. On self-hosted open-weight models, the realistic per-run cost is GPU-hours, not API dollars. This is extrapolated from the cited token-per-step figure; it is not a measured agentworld number. Because the context-accumulation finding implies superlinear cost in steps, use memory summarization and keep prompts stable so prefix caching keeps hitting.
- The archetype / OASIS mixed LLM-plus-rule-agent design is the bridge to the "cheaper large-scale simulation": LLM agents set the behavior of archetypes, and rule agents fill the population.

### Gaps
- No authoritative, current cost-per-agent-step benchmark for self-hosted open-weight models in multi-agent simulation was found.
- I did not confirm the vLLM batch-invariant flag in official docs.
- OTel GenAI agent conventions are still Development status, and attribute names may change.
- No head-to-head benchmark of Concordia vs AgentScope vs OASIS throughput was found.

---

## Q3. Visualization and interactive exploration of agent-based / economic simulations and their uncertainty

### Takeaway
Agentworld needs at least four visual modes, and a 3D sphere covers only one. (1) *Flow and structure*: Sankey diagrams for sector or layer flows, chord diagrams and hierarchical edge bundling for trade matrices, GPU force graphs (Cosmograph) for transaction networks, and "depth" views of intermediation chains. (2) *Regime and parameter space*: basin and phase maps, plus visual parameter-space analysis over the emulator. (3) *Uncertainty*: ensembles, fan charts, quantile dotplots, and hypothetical outcome plots (HOPs). (4) *Traces*: hierarchical, summarized event timelines of LLM-agent behavior (AgentLens, Docent, Inspect viewer). For the public, explorable explanations in the style of Bret Victor and Nicky Case, which guide the reader through a live simulation, outperform open sandboxes.

### Cited Findings

**Visual analytics for ABMs and simulation ensembles**
- A JASSS (2015) article on ABM output analysis covers variance, statistical testing, sensitivity analysis, and visualization "as a medium for both analysis and exposition". — [JASSS 18(4) 4](https://jasss.soc.surrey.ac.uk/18/4/4.html)
- "The Practice of Agent-Based Model Visualization" (Dorin and Geard, Artificial Life 2014). — [preprint PDF](https://users.monash.edu/~aland/PAPERS/ArtificialLife_AgentModelVis_preprintWWW2014.pdf)
- Matković et al. (WSC 2018) on visual analytics for simulation ensembles points to Sedlmair et al.'s 2014 framework for visual parameter space analysis (vISAS). — [WSC 2018 paper](https://www.informs-sim.org/wsc18papers/includes/files/028.pdf); Sedlmair et al. 2014, IEEE TVCG, "Visual Parameter Space Analysis: A Conceptual Framework" (not re-verified this session)
- A Virginia Tech dissertation on visual analytics for high-dimensional simulation ensembles combines sensemaking with ML and statistics. — [VTechWorks](https://vtechworks.lib.vt.edu/items/f0e43bfb-95b0-4da8-970e-68974201e13b)
- A 2025 survey on human-AI interaction in agent-based modeling traces the progression from statistical charts to dashboards to integrated visual analytics. — [arXiv:2502.18145](https://arxiv.org/pdf/2502.18145)
- Mesa 3 (Python ABM) ships SolaraViz, a browser-based interactive visualization. Later versions added a render-interval slider (3.1.3) and an embedded Python console (3.2). Mesa 3.4 requires Python 3.12 or later, 3.5.x is the current stable line, and 4.0 is in development. — [Zenodo Mesa 3.0](https://zenodo.org/records/14059185); [Mesa 3.5.1](https://zenodo.org/records/19032737); [JOSS paper](https://theoj.org/joss-papers/joss.07668/10.21105.joss.07668.pdf); [PyPI](https://pypi.org/project/Mesa)
- NetLogo / NetLogo Web is the classic interactive ABM environment with BehaviorSpace for parameter sweeps ([ccl.northwestern.edu/netlogo](https://ccl.northwestern.edu/netlogo/)). (Not re-verified this session.)

**LLM-agent trace and behavior visualization**
- AgentLens (Lu et al. 2024) uses LLM summarization to build a *hierarchical temporal* view of agent event sequences, with "cause tracing" between events. It has three linked views and a user study, and is designed for generative-agent towns. — [arXiv:2402.08995](https://arxiv.org/abs/2402.08995) (VIS venue unconfirmed)
- Docent: rubric scoring and clustering across thousands of transcripts, with cited claims. — [docs.transluce.org](https://docs.transluce.org/analysis/overview.md)
- Inspect `inspect view`: a per-sample message and score viewer. — [inspect.aisi.org.uk/log-viewer.html](https://inspect.aisi.org.uk/log-viewer.html)

**Uncertainty visualization**
- HOPs (Hullman, Resnick, Adar, PLOS ONE 2015) animate random draws from a distribution. They gave much more accurate judgments about two or three quantities than error bars or violin plots. — [UW IDL](https://idl.uw.edu/papers/hops)
- HOPs for trends (Kale, Nguyen, Kay, Hullman, TVCG 2019) were compared with error bars and line ensembles. HOPs help untrained viewers judge trends in ambiguous data. — [UW IDL](https://idl.uw.edu/papers/hops-trends); [PDF](https://mucollective.northwestern.edu/files/2018-HOPsTrends-InfoVis.pdf)
- Adding means to uncertainty visualizations biases readers toward discounting uncertainty, with small but measurable effects. — Kale, Kay, Hullman, TVCG ([arXiv:2007.14516](https://arxiv.org/pdf/2007.14516v3.pdf))
- An overview chapter by Padilla, Kay, and Hullman (2020) covers quantile dotplots, ensemble plots, and HOPs. — [PDF](https://moodle2.units.it/pluginfile.php/466375/mod_resource/content/0/Uncertainty_Visualization_Padilla_Kay_Hullman_2020.pdf)

**Explorable explanations (public audiences)**
- Bret Victor's 2011 essay "Explorable Explanations" introduced the term and the critique that most widgets dump the user in a sandbox to "figure it out", which is not an explanation. — [worrydream.com](https://worrydream.com/ExplorableExplanations/)
- Parable of the Polygons (Vi Hart and Nicky Case, 2014) is an agent-based Schelling segregation explorable. Small individual bias produces large collective segregation, readers start by drag-and-drop, and the abstract shapes avoid racial markers. — [Wikipedia](https://en.wikipedia.org/wiki/Parable_of_the_Polygons); [Case, "How I make an explorable explanation"](https://blog.ncase.me/how-i-make-an-explorable-explanation/)
- Case raises whether an explorable can let readers challenge the author's conclusions using the author's own simulation. — [blog.ncase.me/explorable-explanations](https://blog.ncase.me/explorable-explanations)
- Curated list: [awesome-explorables](https://github.com/blob42/awesome-explorables). Distill's "Communicating with Interactive Articles" (Hohman et al. 2020, [distill.pub/2020/communicating-with-interactive-articles](https://distill.pub/2020/communicating-with-interactive-articles/)) is the design-research reference (not re-verified this session).

**Large network rendering**
- Cosmograph / `@cosmograph/cosmos` runs the force layout entirely in GPU shaders. The vendor claims about 1M nodes and several million edges in real time. An SC25 poster reports 5M nodes in about 5 minutes via the Python API, with a large FPS drop and 12 GB of RAM. Installable with `pip install cosmograph`. iOS 15.4+ lacks a needed WebGL extension. The license is inconsistent between mirrors (MIT vs CC-BY-NC). — [GitHub cosmos](https://github.com/supernotes/cosmos); [SC25 poster](https://sc25.supercomputing.org/proceedings/posters/poster_files/post113s2-file3.pdf); [Nightingale: million-node graphs](https://nightingaledvs.com/how-to-visualize-a-graph-with-a-million-nodes/); [cosmograph.app docs](https://cosmograph.app/docs/cosmograph/Introduction)

### Inferences
Recommended visual vocabulary for agentworld, mapped to its hypotheses:
- **Intermediation (dissolve vs multiply):** (a) An "intermediation depth" histogram or ridgeline of path lengths from producer to final consumer per run, with ensemble bands. (b) A Sankey of value flow through layers (producer → agent intermediaries → platforms → consumer), with node width showing value retained at each layer, i.e. the rent captured. (c) Hierarchical edge bundling or a chord diagram of the agent-to-agent transaction matrix, grouped by role. (d) A Cosmograph force view of the raw transaction graph for exploration at thousands of nodes.
- **Nominal vs real welfare gap:** a paired time series (nominal and real) with fan charts or HOPs across seeds. The gap itself gets its own panel with a quantile dotplot at the final time, so means do not mislead (Kale et al.).
- **Governance and capture:** a Lorenz curve or HHI over time, small multiples by governance regime, and capture events annotated from trace summaries (AgentLens-style hierarchy).
- **Abstraction-layer decoupling:** a layered, stacked flow view. The existing sphere could carry layers as concentric shells, but it should be paired with a 2D coordinated view, since 3D hampers quantitative comparison. This last point is a general visualization principle, not established in the sources found this session.
- **Regime atlas:** a 2D basin or phase map over two parameters, with the emulator mean as color and emulator variance as transparency or hatching, and LLM-run points overlaid. Clicking a point opens the trace viewer. This links the emulator (Q1) to traces (Q2), following Sedlmair-style visual parameter space analysis.
- **Audiences:** economists get Sankey, IO-style matrices, and fan charts. ML researchers get the trace viewer, Docent clusters, and cost/throughput panels. Complexity scientists get basin maps, the MAP-Elites archive grid, and network views. The public gets a guided explorable with a live, small, deterministic replay of a real run, Parable-of-the-Polygons style, with HOPs instead of error bars.

### Gaps
- No dedicated, recent (2022 to 2026) survey of visual analytics specifically for *LLM-agent societies* or ABM *ensembles* was found. AgentLens is the closest system paper.
- No published technique specifically for visualizing "intermediation depth" or chain length in transaction networks was found. The recommendations above are adaptations.
- The Sedlmair et al. 2014 framework was not fetched directly.

---

## Q4. Exemplars of high-quality interactive visualizations of economies and markets

### Takeaway
The strongest exemplars come from national statistical offices (ONS input-output and flow-of-funds tools, Eurostat FIGARO dashboards), academic IO network views, and data-journalism toolchains (OWID Grapher, Observable Plot and Framework, FT Visual Vocabulary). Three patterns repeat: small multiples for change over time, shareable URL state, and "ripple" or what-if interactions showing direct versus indirect effects. These map well onto agentworld's need to show propagation through intermediary layers.

### Cited Findings
- The ONS interactive input-output tool (Mar 2025) shows which industries use a product most and how a demand change ripples through output, wages, and imports, separating direct and indirect impacts. — [ONS blog 2025](https://blog.ons.gov.uk/2025/03/05/interactive-tool-sheds-new-light-on-uk-economy/)
- The ONS flow-of-funds Sankey shows sector interactions by financial instrument. Its stated weaknesses were single-year view and hard-to-see small flows, and the redesign added small multiples for change over time. — [ONS digital blog 2017](https://digitalblog.ons.gov.uk/2017/11/17/flow-of-funds)
- A 2021 Sustainability paper maps monetary input-output tables to Sankey diagrams via their structural similarity to energy Sankeys. — [MDPI Sustainability 13(21):12239](https://0-www-mdpi-com.brum.beds.ac.uk/2071-1050/13/21/12239)
- The University of Michigan has a force-directed network of the 2012 US IO table, with node size for sector output and link width and darkness for exchange value. — [umich ionetwork12](https://websites.umich.edu/~mingxu/ionetwork12)
- Georgia input-output Sankey dashboards keep country and year selection in the URL hash for shareable links. — [model.georgia.org IO Sankey](https://model.georgia.org/io/charts/sankey)
- The Eurostat FIGARO globalisation dashboard lets users customize interactive charts and compare countries. — [Eurostat visualisations](https://ec.europa.eu/eurostat/web/esa-supply-use-input-tables/visualisations)
- Our World in Data's open-source Grapher has chart, map, and table tabs, a time slider, and shareable state ([github.com/owid/owid-grapher](https://github.com/owid/owid-grapher)). Observable Plot and Framework handle notebook-to-dashboard publishing ([observablehq.com/plot](https://observablehq.com/plot/)). The FT Visual Vocabulary chart-selection guide is at [github.com/Financial-Times/chart-doctor](https://github.com/Financial-Times/chart-doctor). (Not re-verified this session.)

### Inferences
- The ONS "ripple" interaction (perturb one node, see direct vs indirect propagation) is a ready template for an agentworld "shock an intermediary layer" control. Show nominal and real effects side by side.
- Store experiment ID, seed, and view state in the URL, as the Georgia dashboards and OWID do, so every chart in a paper or explainer links to the exact run and view. This also supports reproducibility (Q2).
- Small multiples across governance regimes or environment families beat animating a single 3D scene for comparison. Reserve the sphere for the public-facing "hero" view.

### Gaps
- I did not retrieve specific Bloomberg or FT interactive pieces on markets or supply chains this session, and cannot cite particular articles.
- Federal Reserve Z.1 flow-of-funds interactive tools were not checked.
- No interactive visualization of *agentic* (AI-agent) markets in production journalism was found.
