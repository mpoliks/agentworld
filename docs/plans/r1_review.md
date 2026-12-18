# R1 · M1 analysis and independent replication preparation

**Offline preparation only. Hold M1 and M2 on Runpod.** No launch or
GPU time requested. M3 remains design only. See [operator coordination](https://github.com/mpoliks/agentworld/pull/2#issuecomment-7845564296).
This work reads the [original decision rule](m1_margin_swap.md) and its
exports without changing the registered code.

## Review a single export

Use a full Git clone containing a4ef8b1, Python and Node as in the
[operator guide](m1_operator.md). Run from the review branch root.
The first command below generates a local scripted demonstration. The
second is for later use with an actual operator export.

```bash
.venv/bin/python -m scripts.astra.review.demo .agentworld/astra/demo-new
.venv/bin/python -m scripts.astra.review.report tensorbook "$EXPORT_DIR" "$REVIEW_DIR"
```

The operator supplies one complete directory with pairs.csv and
summary.json and attests the host identity. Confirm the machine and
archive hash against that receipt. The file format records CUDA for both
machines. Site names are supplied by the reviewer and cannot authenticate
hardware. Never overwrite or merge exports with identical CUDA batch names.
Keep incoming copies under separate tensorbook and runpod roots. Retain the
operator's original files unchanged. Never commit raw responses.

The reviewer checks the fixed revision, tracked file hashes, recorded
build, flags, model, stage, plan and request count. It requires archive
and template digests and uses the frozen reanalysis to recompute scores
and paired comparisons from the exported rows. A matching summary does
not verify raw text, the actual device or the private archive. Those
require operator checks. Block interpretation on a provenance discrepancy.

The HTML view plots the bounds on the full −1 to +1 scale. The primary
CSV includes counts, missing blocks, estimates and uncertainty. The cell
CSV separates presentation, instruction and price. Only a study passing
the validity gate is evaluated against the decision criteria. No comparisons
are pooled. Report Tensorbook and any future separately cleared replication
side by side with their own denominators, intervals and provenance. Same-seed
hardware runs are matched replays. Do not double the independent sample size.
Never use the pilot's table outcome to replace the primary primitives arm.

## Offline cloud rehearsal

The following example uses illustrative inputs. The command creates a
local file without contacting a provider. Nothing in this workstream
accepts credentials or submits a deployment. Inspect the output and discard
stale timestamps. The candidate configuration is incomplete by design.

```bash
.venv/bin/python -m scripts.astra.review.prepare --rate 0.89 --other 0.10 --remaining 1.00 --minutes 30 .agentworld/astra/preflight-example.json
```

The example budgets 0.445 USD for compute plus 0.10 USD for other charges.
These figures do not represent an available balance or renewed approval.
The helper rejects rates above the HW1 reference, durations over 45 minutes,
zero overhead allowance and amounts exceeding the supplied remaining limit.
This is a preflight window only. It cannot cover a longer study. The
calculation is a planning check, not an enforceable provider billing cap.

Before any future operator deployment:

1. Obtain explicit clearance for the site, sequence, study revision and
   spending limit. Reconcile all prior charges. Confirm live rates, storage,
   availability and a reserve for teardown. No overlap with Factory.
2. Use the reviewed image digest, clean checkout of a4ef8b1 and verified
   archives in a separate workspace. Copy only the host check outside the
   checkout. Run `bash /path/to/host_check.sh` there. It assumes GNU tools
   and the documented CUDA archive layout. Stop on any discrepancy.
3. Require a provider-acknowledged future stop time and no restarts. Record
   the actual Pod ID, quote, image digest, driver, location and start time.
   Keep external ports closed. Verify the deadline and monitor charges.
   Stop immediately if safeguards fail. The offline helper cannot do this.
4. Approval of a preflight cannot authorize a pilot or study. For any
   eventual study agree separately on enough time, budget, operator
   supervision and a private durable checkpoint destination **before**
   launching. Ephemeral storage alone risks losing decisions on shutdown.
   Preserve the original operator's stage checks. Never replace a reply.
5. Export and checksum before shutdown. Verify copies independently, release
   the disposable Pod, check for residual volumes and reconcile settled
   charges. Keep a private hardware receipt alongside the archive.

## Acceptance checks

Run `.venv/bin/python -m pytest -q scripts/astra/review` and
`bash -n scripts/astra/review/host_check.sh`. Tests use simulated records
only in temporary paths. The actual CUDA host check, deployment controls
and analysis of real exports remain untested pending clearance.
