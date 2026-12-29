#!/bin/sh
# Runs a command of this repository inside a small Linux, on a Mac or anywhere else with Docker:
#
#   scripts/in_docker.sh python -m scripts.swarm.native.handover --box
#
# The repository is shared with it, so results appear in the usual folders. OPENROUTER_API_KEY is handed on if it is set.
# The first call builds the image, which takes a few minutes. Use a normal clone, not a git worktree.
#
# Agents write programs, and each one runs in a closed box: no network, nobody's rights, none of our files. To close that box
# the container needs one more right than usual (SYS_ADMIN) and no filter on system calls. It is not a --privileged one.
set -eu
[ $# -gt 0 ] || { sed -n '2,/^set/p' "$0" | sed '$d;s/^# \{0,1\}//'; exit 2; }
cd "$(dirname "$0")/.."
docker info >/dev/null 2>&1 || { echo "Docker is not running. Start Docker Desktop first." >&2; exit 1; }
docker build -q -t agentworld docker >/dev/null
[ -t 0 ] && [ -t 1 ] && tty=-it || tty=
exec docker run --rm --init $tty --cap-add SYS_ADMIN --security-opt seccomp=unconfined --security-opt apparmor=unconfined \
    -e OPENROUTER_API_KEY -v "$PWD:/home/agentworld" agentworld "$@"
