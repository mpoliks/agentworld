# M1 · Operator handoff

**No inference authorized by this document.** [Decision sheet](m1_margin_swap.md)
and implementation require review and merge before launch. Marek controls
the GPU queue. Never overlap a Factory worker. Reference backend is CUDA
on the Tensorbook. Metal requires independent operator approval and local
safety clearance. Never pool backends or substitute a model in this study.

## CPU validation

From a clean repository root, Python 3.12 with tensorbook extra and Node
18.20.8 or a tested compatible build. No new Python dependencies.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
py=.venv/bin/python
$py -m pytest -q scripts/astra/m1
$py -m scripts.astra.m1.economy
$py -m scripts.astra.m1.analysis
$py -m scripts.astra.m1.power
$py -m scripts.astra.m1.operator plan smoke
```

[Scripted controls](../../outputs/astra/m1/fixtures/controls.json) include
16 fixture blocks (900001–16) per policy. These and the [benchmark](../../outputs/astra/m1/benchmark.json)
are CPU evidence only. No raw model responses belong here.

## Hardware pin and previous stops

Use the repository's [gemma4 pin](../../scripts/open_models.py) for
unsloth/gemma-4-12b-it-GGUF revision fc034cfff751157913579611efad8462ac1be606,
gemma-4-12b-it-Q4_K_M.gguf, 7,121,861,440 bytes, SHA-256
0a270ec9fe6b34f4a0d33992b6135117b484ebc4766ab76b51d4ae8c457e4c42.
Use llama.cpp b13304-2dbf557c4 in .agentworld/runtime/llama-b13304.
See [CUDA archive verification](../tensorbook-pilot.md). For Metal the
macos-arm64 release archive SHA-256 is
6c4d5ed3789979c6fc1849fea865f81e1bb3cc076eda7c2dfeb5b8a00e27f769.
Explicit CUDA0 or MTL0, one private Unix socket, one slot, offline,
4096 tokens, Jinja template, no reasoning, cache RAM zero, six CPU threads,
fit target 2048 MiB CUDA or 1024 MiB Metal.

On 17 December 2026 at 14:45 UTC the 16 GiB M1 was at warning pressure
(level 2), 103 MiB unused per top, 7,401 MiB compressor and 13,989 MiB
swap used. memory_pressure reported 34% system-wide free. That indicator
is not an allocatable GPU budget. Earlier metal01 stopped before spawn
at warning. metal02 started normal, reached 3,363 MiB sampled process RSS
then stopped at warning while loading. Neither produced a response.
The file passed a fresh streaming size and checksum check. No new load.

Weight file 6.63 GiB. Reading the local GGUF header gives 40 sliding layers
with 8 × 256 KV elements and eight global layers with 1 × 512. Assuming
two-byte keys and values, estimate 384 MiB with 1024/4096 tokens respectively
or 1,344 MiB if all retain 4096. Weights plus this example cache amount
to roughly 7.0–7.95 GiB before buffers, graph, alignment and OS. Actual
residency and offload need measurement. Aim for roughly 9–10 GiB of
headroom as a planning allowance, with normal pressure and stable swap.
No application closures or guard changes. Smaller exploratory candidate
only under a separate protocol is the pinned qwen2.5-1.5b-instruct-q4_k_m.gguf
(1,117,320,736 bytes). No download or automatic fallback.

## Human gates and exact commands

Review the code and CPU outputs, merge the protocol, fetch origin, use a
clean checkout at that exact reviewed merged revision, and record its hash.
Verify GPU worker exclusivity, installed artifact hashes and available
resources. On Mac check sysctl pressure, swap and memory_pressure first.
No launch on warning or critical pressure. Use the same backend throughout.
These commands are for the authorized operator only. Select the backend
once and run each stage separately after review of its predecessor.

```bash
py=.venv/bin/python
backend=cuda   # metal only on a separately cleared Mac
rev=$(git rev-parse HEAD)
$py -m scripts.astra.m1.operator launch smoke --backend "$backend" --reviewed-revision "$rev" --operator-approved
$py -m scripts.astra.m1.operator export smoke --backend "$backend"
```

Post smoke timing, token counts, validity, actual offload from the log,
slot and template checks. Halt on partial offload requiring investigation,
invalid smoke, unsafe memory, server errors or template mismatch. After
smoke review use the following in tmux agentworld-m1-gemma4-cuda-pilot
(or the corresponding Metal session).

```bash
$py -m scripts.astra.m1.operator launch pilot --backend "$backend" --reviewed-revision "$rev" --operator-approved
$py -m scripts.astra.m1.operator export pilot --backend "$backend"
```

After pilot review and explicit clearance use agentworld-m1-gemma4-cuda-study.

```bash
$py -m scripts.astra.m1.operator launch study --backend "$backend" --reviewed-revision "$rev" --operator-approved
$py -m scripts.astra.m1.operator export study --backend "$backend"
```

Budget at 1/3/10 seconds per call is 4/12/40 seconds smoke, 6.4/19.2/64
minutes pilot and 2.56/7.68/25.6 hours study, plus startup and monitoring.
These are scenarios. Replace with observed pilot rate before scheduling.
Allow up to 1,179,648 completion tokens in the study. Eight-slot Factory
timings do not establish single-slot throughput.

Raw checkpoints live in .agentworld/m1/m1-gemma4-BACKEND-STAGE. An M1
lock prevents concurrent M1 workers. Check the separate Factory queue
manually. STOP in a batch directory requests shutdown. Metal checks
pressure, swap growth above 256 MiB, telemetry and a 300-second worker
cap every second, starts no new call after 240 seconds and stops on
invalid replies. A Metal continuation requires fresh human clearance.
Never remove a saved reply to resume. Inspect partial files and error logs
before restarting with the same command. A changed plan requires a new
batch. Archive the sealed raw directory outside Git with SHA-256.
Commit only reviewable M1 summaries and paired scores under
outputs/astra/m1/model/m1-gemma4-BACKEND-STAGE, separate from Factory.
Report failures and shutdowns. No reuse of an old batch for revised code.

From a published batch directory, regenerate the primary contrasts and
check the reported scores without private replies using this command from
the repository root. Read valid_fraction against the stage gate before
interpreting the intervals. Auditing individual scores requires the archive.

```bash
$py -m scripts.astra.m1.analysis --reanalyse outputs/astra/m1/model/m1-gemma4-cuda-study
```
