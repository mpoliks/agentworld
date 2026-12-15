"""Read-only terminal monitor for local Agentworld batches. No model or GPU required."""

import argparse
import json
import os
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


def children(pid):
    try:
        out = subprocess.check_output(["pgrep", "-P", pid], text=True, timeout=2)
    except (OSError, subprocess.SubprocessError):
        return []
    return out.split()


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
            if any("pidwait" in line for line in start):
                state = "queued"
            else:  # a `sh -c "job; exec bash"` wrapper reports the shell while its job runs
                pid = tmux("display-message", "-p", "-t", pane, "#{pane_pid}")
                state = "running" if pid and children(pid[0]) else "shell open"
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


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def ago(seconds):
    seconds = max(0, int(seconds))
    return f"{seconds // 3600}h {seconds // 60 % 60}m" if seconds >= 3600 else f"{seconds // 60}m {seconds % 60}s"


def factory_v2(root, now=None, stall=600):
    """Planned vs saved unique rounds per seed, including seeds not yet started."""
    now = now or time.time()
    for plan_path in sorted((root / "factory-v2").glob("*/plan.json")):
        batch = plan_path.parent
        plan = json.loads(plan_path.read_text())
        runner = {}
        if (batch / "runner.json").exists():
            runner = json.loads((batch / "runner.json").read_text())
        live = bool(runner) and alive(runner["pid"])
        per = plan["planned_unique_rounds_per_seed"]
        total = per * len(plan["seeds"])
        rows, done_all = [], 0
        for seed in plan["seeds"]:
            sdir = batch / f"s{seed}"
            files = sorted(sdir.glob("*/[0-9][0-9].json"), key=lambda p: p.stat().st_mtime)
            done_all += len(files)
            last = files[-1].stat().st_mtime if files else None
            error = sdir / "error.json"
            if (sdir / "summary.json").exists():
                state = "completed"
            elif error.exists() and (last is None or error.stat().st_mtime >= last) and not live:
                state = "failed: " + json.loads(error.read_text())["error"][:80]
            elif not (sdir / "manifest.json").exists():
                queued = live and seed in runner.get("seeds", [])
                state = "queued" if queued else "not started"
            elif live:
                ref = last or runner.get("started", now)
                state = "stalled?" if now - ref > stall else "running"
            else:
                state = "stopped (no live runner)"
            line = f"  s{seed}: {len(files)}/{per} rounds  {state}"
            if files:
                recent = [p.stat().st_mtime for p in files[-11:]]
                line += f"  last {files[-1].parent.name}/{files[-1].name} {ago(now - last)} ago"
                if len(recent) > 1 and state in ("running", "stalled?"):
                    rate = (recent[-1] - recent[0]) / (len(recent) - 1)
                    left = per - len(files)
                    line += f"  {rate:.1f}s/round  ETA seed {ago(left * rate)}"
                    pending = [s for s in runner.get("seeds", []) if s > seed]
                    if pending:
                        line += f", +{ago(len(pending) * per * rate)} for queued seeds"
            rows.append(line)
        yield (
            f"Factory V2 / {batch.name} ({plan['model']}, {len(plan['arms'])} arms, "
            f"warmup {plan['warmup']}): {done_all}/{total} planned unique rounds"
            + ("" if live else "  [runner not alive]")
        )
        yield from rows


def snapshot():
    lines = [time.strftime("Agentworld  %Y-%m-%d %H:%M:%S %Z")]
    panes = list(sessions())
    lines.extend(f"{name}: {state}" for name, state in panes)
    if not panes:
        lines.append("No Agentworld tmux sessions visible; worker state unknown.")
    lines.extend(["", *saved(RUNS), *factory_v2(RUNS)])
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
