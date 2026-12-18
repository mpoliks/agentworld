# HW1 · Synthetic CUDA hardware benchmark

18 December 2026. No economic decisions, Factory inputs or M1/M2 cases.
Runpod Secure Cloud, one RTX 4090, driver 595.112.13, image
`runpod/pytorch:1.0.2-cu1281-torch280-ubuntu2404`, 35 GB temporary disk,
no mounts or public ports. The M1 Gemma 4 12B Q4_K_M and CUDA 12.8
llama.cpp archive SHA-256 checks passed. Server build b13304-2dbf557c4,
one 4096-token slot, template present. CUDA detected, 7910 MiB server
process memory sampled after requests. No explicit layer count confirmed.

| Probe | Observation |
|---|---|
| Seven color JSON requests, 346 prompt tokens | 7 correct, median 0.285 s |
| Twelve numeric JSON copies, 189–374 prompt tokens | 12 correct, median 0.599 s |
| llama-bench pp512, four repetitions | 8225.95 ± 93.51 tokens/s |
| llama-bench tg128, four repetitions | 107.09 ± 0.06 tokens/s |

Timings are local to the container. Standalone throughput does not include
the chat template, grammar or HTTP overhead. Synthetic copying does not
test economic reasoning. Use a separately cleared pilot for scheduling.

[Replay script](../../scripts/astra/hardware/cuda_check.sh) for an empty
authorized disposable host only. Run with bash. It downloads both pinned
artifacts and leaves them in temporary storage until host disposal.
The original shell stopped after the color test because a grep for
“offloaded” found no match. Numeric copy and standalone timings ran
separately on the same Pod. This consolidated replay makes that lookup
nonfatal and adds a private working directory and server cleanup. Syntax
checked locally, no second rental. Pod terminated and absence verified.
