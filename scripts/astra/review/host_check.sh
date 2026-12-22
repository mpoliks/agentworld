#!/usr/bin/env bash
# Read-only inside an operator-provided host. No server, inference or download.
set -euo pipefail
test "$(git rev-parse HEAD)" = a4ef8b1791d6f179fad6a26f586fccaf337f6c6d
test -z "$(git status --porcelain)"
archive=.agentworld/runtime/llama-b13304-bin-ubuntu-cuda-12.8-x64.tar.gz
server=.agentworld/runtime/llama-b13304/llama-server
weights=.agentworld/models/gemma-4-12b-it-Q4_K_M.gguf
echo "4608f69e25a100abf69f96a44d44cbf5adb0fc35ff8af2608d1a48ca75211772  $archive" | sha256sum -c -
echo "0a270ec9fe6b34f4a0d33992b6135117b484ebc4766ab76b51d4ae8c457e4c42  $weights" | sha256sum -c -
tar -xzOf "$archive" llama-b13304/llama-server | cmp - "$server"
test "$(nvidia-smi --query-gpu=name --format=csv,noheader)" = "NVIDIA GeForce RTX 4090"
nvidia-smi --query-gpu=name,driver_version,memory.total,memory.free --format=csv
"$server" --list-devices 2>&1 | grep 'CUDA0: NVIDIA GeForce RTX 4090'
node --version
.venv/bin/python --version
.venv/bin/python -m scripts.astra.m1.economy | diff - outputs/astra/m1/benchmark.json
echo 'Host checks complete. No clearance or inference.'
