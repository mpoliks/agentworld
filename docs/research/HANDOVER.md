# Astra handover · 2026-12-16

Start on astra/testing. Read AGENTS.md, [log](astra.md), tracker and study protocols.
Fetch origin, inspect open PRs, compare with origin/main and preserve local changes.
Last upstream check a5d902b. F3 recorded running on Marek's Tensorbook. No interim
analysis. Nothing merged into main. Workstream branches share that same base.

- ws/H6-agent-instructions · edb6103 ready for review.
- ws/H3-replay · f33c926 and 702b5f5. Read [comparator](../plans/h3_replay.md)
  and [scale](../plans/h3_scale.md). Both original tests still fail by design of
  this audit. Decide reference topology and interaction exposure before fixes.
- ws/metal-portability · 4ae2db2. [Probe](../plans/metal_portability.md)
  only. No standing authorization for model studies or overnight runs.
- See .agentworld/astra for local telemetry and logs. Preserve all prior
  directories. Leave user applications running.
- Next check upstream F3 export for completeness and hashes. If complete,
  run preregistered analysis unchanged and explicitly report effect direction.
  If pending, prepare the separate CPU normalization control and H5 CI proposal.
- Verified pinned weights are local. Probe stopped at one-slot loading under
  pressure. No throughput data. Do not assume overnight capacity. The next
  portability test needs additional headroom and a fresh scratch path.
