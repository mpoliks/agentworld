# Agentworld research instructions

## Start each session

- Always run `bash scripts/astra/session.sh` before research. Check upstream
  revisions, active work, issues, commit comments, PR conversations, inline
  comments and formal reviews, including on closed PRs. Compare timestamps
  and links against the last handover. Read new feedback in context, report
  actionable changes from Marek and log their disposition and latest check.
  Treat any failed check as incomplete. Never assume silence or approval.
  Keep M1 first in the inference queue ahead of M2. Only Marek schedules GPU work.

- Read [the shared plan](docs/plans/test_plan.md), especially roles, tracker and
  invariants, the relevant study protocol and [epistemic status](docs/concepts/epistemic_status.md).
  Read any branch handover and research log. Check git status, fetch origin,
  compare HEAD with origin/main and inspect open PRs and active batches before
  choosing work. If offline, record the last verified revision and defer publication.
- Work on one `ws/<id>-<slug>` branch per workstream. Preserve local changes.
  Update the tracker in the same PR. The other collaborator reviews the work.
  Never merge or publish without authorization.

## Protect the evidence

- Marek operates the Tensorbook. Agents plan, implement, run CPU checks and
  analyse committed summaries. Agents never launch GPU jobs or write under
  `.agentworld/runs/`. Only one operator GPU worker may run at a time.
- Preserve V1 files, all completed batches and source pinned by ongoing work.
  Add new stages in new modules. Never replace a saved decision. Use fresh
  scratch directories and explicit output arguments for controls. Never commit
  model weights, raw rounds, credentials, local caches or machine logs.
- Batch names follow `<stage>-<model>[-<variant>]`. Factory seeds 1–3 and
  101–108 are used. Reserve 201–299 for stage 3, 301–399 for stage 4 and
  401–499 for cross-model replication. Do not reuse model seeds across stages.
  Keep scripted fixtures separate from model evidence.
- Label exploratory work. For confirmation, merge the protocol before launch,
  including arms, seeds, horizon, outcome, test and decision rule. Record the
  commit. No interim F3 analysis. Never change a running protocol or loosen a
  test threshold to obtain a pass.

## Before future model studies

- Require a separate short comprehension check before any study decisions.
  Specify roles, a material implication, correct responses, fresh seeds and
  a stop rule before inference. Repeat after model, task or wording changes.
  Never feed answers into decisions. Archive failures and seek review.
- Check block IDs and derived response seeds against operator use before
  proposing or running a study. M1B blocks 171001–171016, 173000–173016 and
  174000–174016 are consumed. Protect proposed blocks in open requests too.
  See [the corrected M1 request](https://github.com/mpoliks/agentworld/pull/11).

## Validate and hand off

Use the Python 3.12 tensorbook extra. From the repository root in bash or zsh run

```bash
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q \
  engine/tests/test_{local_pilot,swarm,factory,factory_v2,factory_v2_stage2,factory_v2_stage3,factory_export,progress,rng_isolation,productive_folding}.py
scratch=$(mktemp -d)
.venv/bin/python -m scripts.swarm.factory_v2.stage3 --controls --seeds 1 --out "$scratch"
```

Run relevant CPU regressions and Ruff on changed Python files. Explain skips and
failures. Canonical baseline drift blocks merging. Never regenerate baselines to
make the suite pass.

A launch PR includes design, new modules, CPU tests, scripted metric checks,
batch name, seeds, exact launch command and runtime estimate. Marek reviews,
merges, smoke-tests one seed, runs and monitors the batch, archives raw data
with checksums and commits exports under `outputs/factory/<batch>/`.
Verify hashes and completeness before analysis. Generate numbers with scripts,
report paired seed differences, uncertainty and assumptions, and send findings
through review before citation. Record revision, commands, failures and next
decision in the handover.
