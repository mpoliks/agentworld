"""Read-only terminal monitor for local Agentworld batches. No model or GPU required."""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

from scripts.swarm.factory import ARMS, END, SPLIT, WARMUP

RUNS = Path(__file__).resolve().parents[1] / ".agentworld/runs"
# Factory branches share warmup; shock also shares closed's history through SPLIT.
ROUNDS = WARMUP + (len(ARMS) - 1) * (END - WARMUP) + END - SPLIT


def tmux(*args):
    try:
        return subprocess.check_output(
            ["tmux", *args], text=True, stderr=subprocess.DEVNULL, timeout=2
        ).splitlines()
    except (OSError, subprocess.SubprocessError):
        return []


def sessions():
    fmt = "#{session_name}|#{pane_id}|#{pane_dead}|#{pane_dead_status}|#{pane_current_command}"
    for row in tmux("list-panes", "-a", "-F", fmt):
        if not row.startswith("agentworld-"):
            continue
        name, pane, dead, code, command = row.split("|", 4)
        if dead == "1":
            yield name, "finished" if code == "0" else f"stopped (exit {code or '?'})"
            continue
        output = tmux("capture-pane", "-p", "-J", "-t", pane)
        last = next((s.strip() for s in reversed(output) if s.strip()), "")
        if command == "pidwait" or last.lower().startswith("waiting for"):
            state = "queued"
        elif command in ("bash", "sh", "zsh"):
            # The handoff shell waits for the preceding batch via pidwait.
            start = tmux("display-message", "-p", "-t", pane, "#{pane_start_command}")
            state = "queued" if any("pidwait" in line for line in start) else "shell open"
        else:
            state = "running"
        yield name, f"{state}  {last[:116]}".rstrip()


def saved(root):
    # Report started seeds only: earlier batches didn't record a planned seed count.
    for model in sorted((root / "factory-v1").glob("*")):
        seeds = sorted(p.parent for p in model.glob("s*/manifest.json"))
        if not seeds:
            continue
        policy = json.loads((seeds[0] / "manifest.json").read_text())["policy"]
        if "script" in policy:
            continue
        files = [p for seed in seeds for p in seed.glob("*/[0-9][0-9].json")]
        total = len(seeds) * ROUNDS
        complete = sum((seed / "summary.json").exists() for seed in seeds)
        yield (
            f"Factory V1 / {model.name}: {len(files)}/{total} rounds across "
            f"{len(seeds)} started seeds, {complete} finished"
        )
        if files:
            latest = max(files, key=lambda p: p.stat().st_mtime_ns)
            stamp = latest.stat().st_mtime
            age = max(0, int(time.time() - stamp))
            yield f"  Last save: {latest.relative_to(model)} ({age // 60}m {age % 60}s ago)"

    for model in sorted((root / "swarm-v0").glob("*")):
        if not model.is_dir() or model.name == "rational":
            continue
        done = len(list(model.glob("*/s*/metrics.json")))
        failed = len(list(model.glob("*/s*/error.json")))
        yield f"Swarm V0 / {model.name}: {done} runs finished, {failed} failed"
        for log in sorted(model.glob("*/s*/turns.jsonl")):
            if (log.parent / "metrics.json").exists() or (log.parent / "error.json").exists():
                continue
            try:
                with log.open("rb") as stream:
                    turns = sum(line.endswith(b"\n") for line in stream)
                yield f"  {log.parent.relative_to(model)}: {turns} agent turns saved"
            except FileNotFoundError:
                continue  # a retry just replaced this run


def snapshot():
    lines = [time.strftime("Agentworld  %Y-%m-%d %H:%M:%S %Z")]
    panes = list(sessions())
    lines.extend(f"{name}: {state}" for name, state in panes)
    if not panes:
        lines.append("No Agentworld tmux sessions visible; worker state unknown.")
    lines.extend(["", *saved(RUNS)])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--watch", action="store_true", help="Refresh every five seconds")
    if not parser.parse_args().watch:
        print(snapshot())
        return
    try:
        while True:
            print("\033[2J\033[H" if sys.stdout.isatty() else "", end="")
            print(
                snapshot(), "\n\nRefreshing every 5s. Ctrl+C stops only this monitor.", flush=True
            )
            time.sleep(5)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
