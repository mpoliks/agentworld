# Cycle 4B · Reproduction and safeguards

From repository root on macOS, with Node 18.20.8, project Python 3.12,
pandas, NumPy and SciPy. Use a fresh private destination. No server, model,
network or GPU is needed. The macOS monitor needs permission to lower its
priority and read pressure and worker RSS. The commands below run in sequence.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
s=scripts/astra/longitudinal
py=.venv/bin/python
d=$(mktemp -d)
echo "$d"
node "$s/test.mjs"
"$py" "$s/resume_test.py"
"$py" "$s/run.py" "$d/bench" "$s/bench.json"
"$py" "$s/run.py" "$d/panel" "$s/panel.json"
nice -n 12 "$py" -m scripts.astra.longitudinal.passive "$d/passive2"
nice -n 12 node --max-old-space-size=64 "$s/diagnose.mjs" > "$d/diagnose.json"
"$py" "$s/summarize.py" "$d" "$d/results"
nice -n 12 node --max-old-space-size=64 "$s/neighborhoods.mjs" > "$d/results/groups.csv"
nice -n 12 node --max-old-space-size=64 "$s/neighborhoods.mjs" --pooled > "$d/results/pooled.csv"
node "$s/timing.mjs" > "$d/results/timing-js.json"
nice -n 12 "$py" -m scripts.astra.longitudinal.timing .agentworld/astra/cycle2/holdout > "$d/results/timing-python.json"
```

The optional timing probe skips the ledger sweep when its private Cycle 2
input directory does not exist. Recreate those tapes with the Cycle 2
exposure script if needed. Timing and RSS vary. Protocol commit 11957c7,
initial benchmark 450b4f9, main panel abfb1ca. The current runner adds
locking and diagnostics relative to the initial benchmark. Never resume
an old directory under changed code. The other short diagnostic scripts
are bounded replays, outside the Node job monitor.

## For unattended CPU work

Use run.py with the chosen immutable JSON array. It holds an exclusive
directory lock, fingerprints plan and code, and launches one paired worker
at a time at nice +12. Do not start a second directory concurrently. Each
completed trajectory pair is a checkpoint, written by atomic rename.
A partially completed pair starts from its beginning. There is no mid-pair
snapshot. Keep individual jobs below 600 seconds. A retry validates job
configuration and skips committed pairs. Use a new directory when changing
the plan. Retain the printed path. For example, with d still set above

```sh
tail "$d/panel/progress.log"
touch "$d/panel/STOP"
# After exit and inspection, move the marker and repeat the same command.
mv "$d/panel/STOP" "$d/panel/STOP.previous"
"$py" "$s/run.py" "$d/panel" "$s/panel.json"
```

Progress is appended at launch and every 5,000 turns. Guard checks occur
between jobs and approximately every second during long jobs. Stop on
critical macOS pressure, memory_pressure -Q below 20%, free disk under
1 GiB, sampled worker RSS above 192 MiB, a STOP marker, timeout or worker
failure. The JS old-space limit is 64 MiB with 4 MiB semispaces. Heap
limits are not operating system memory caps. The launcher inserts a 15%
pause capped at half a second. It does not prevent sleep, close apps, clear
swap, change power settings or restart automatically after a reboot.
Use a normal powered session. Avoid a large queue during elevated pressure.
Only the first 160-turn pair has record=true. The raw local JSONL and all
checkpoint directories stay outside Git. Set record only on short exemplars.

## Implementation and audit trail

The stream adapter checks the SHA-256 of the repository's Cycle 4 module
before adapting its loop bounds, time schedule, population, eligible order
and frame emission in memory. It executes only that pinned source. A source
change fails closed. Never accept a new digest without rerunning parity
checks. The original four-bit buyer field aliases buyer 16 with a different
event. Preserve original keys for 0–15. Larger IDs use disjoint high keys
2^31 + 12288t + 4096 lane + 8i + j for order, lapse and routing. The range
is restricted to 100k turns and 512 buyers. Original supply and operator
draws are shared. Fixed-seed determinism is not a proof of PRNG independence.
The N1 extension changes only the range binding inside a private function
and verifies the first 160 frames of both paths in every seed.

Bench and panel times include the Node child lifetime. Run.py's fingerprint
covers the two JS worker files, the runner, the frozen core and the plan.
plan.py regenerates panel.json. The two benchmark seeds are excluded from
the research estimates. summarize.py verifies completeness, common prefixes,
same-date post means and every 10k buyer total against the diagnostic replay.
The runner's controlled interruption test checks that a completed file
survives byte for byte. All eleven N4 arms, the original shock tape, two
risk paths and wide-address boundaries are tested by test.mjs.

## Reading the tables

panel.csv holds seed means and timing. For network jobs post starts at
exit, even in retain and cycles. For risk jobs post means the whole path,
early means the first 20 calendar turns and arm is an unused default.
Use only relevant fields. rec is the end of the first qualifying block
pair, zero means censored. settled is first mean link count two, meaningful
as full recovery only under the direct target. switches counts buyer link
changes after the first 20 post turns. persistent means a lifetime loss
and losses in both final ten-turn blocks. worst is the lowest gap in
complete 20-turn blocks. blackouts counts no-order turns. maxDown refers
to service outage duration. Windows are sampled complete blocks and
closing_links records the last turn of a block. buyers.csv stores cumulative
paired W. In overlap.csv late means cumulative from turn 121 to 10,000.
intervals.csv uses seed means. Risk windows compare 20% expectation against
continuity except terminal windows which compare countdown versus rolling
at the same belief. Calculated fields outside a regime's scope do not
constitute additional hypotheses.
