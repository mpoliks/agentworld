"""Single-worker job checkpoints. Use a fresh directory per immutable plan."""

import fcntl
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

src = Path(__file__).resolve().parent
root = Path(sys.argv[1])
root.mkdir(parents=True, exist_ok=True)
lock = (root / "lock").open("a")
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
os.nice(12)
plan = json.loads(Path(sys.argv[2]).read_text())
digest = hashlib.sha256(json.dumps(plan).encode())
for name in [
    "model.mjs",
    "job.mjs",
    "run.py",
    "../cycle5/job.mjs",
    "../cycle5/stream.mjs",
    "../cycle4/core.mjs",
]:
    digest.update((src / name).read_bytes())
key = root / "fingerprint"
if key.exists() and key.read_text() != digest.hexdigest():
    raise SystemExit("Changed code or plan. Use new checkpoint directory.")
key.write_text(digest.hexdigest())


def guard():
    if (root / "STOP").exists():
        raise SystemExit("Stop requested")
    if sys.platform == "darwin":
        pressure = int(
            subprocess.check_output(["sysctl", "-n", "kern.memorystatus_vm_pressure_level"])
        )
        if pressure >= 4:
            raise SystemExit("Critical memory pressure")
        p = subprocess.check_output(["memory_pressure", "-Q"], text=True, timeout=5)
        if int(p.split()[-1].strip("%")) < 20:
            raise SystemExit("Low system memory")
    if os.statvfs(root).f_bavail * os.statvfs(root).f_frsize < 1024**3:
        raise SystemExit("Less than 1 GiB available")


for i, cfg in enumerate(plan):
    dest = root / f"{i:05}.json"
    if dest.exists():
        if json.loads(dest.read_text())["config"] != cfg:
            raise SystemExit("Invalid checkpoint")
        continue
    guard()
    if "record" in cfg:
        cfg = {**cfg, "record": str(root / f"{i}.partial")}
        Path(cfg["record"]).write_text("")
    start = time.monotonic()
    with (root / "progress.log").open("a") as log:
        print(i, cfg, file=log, flush=True)
        cmd = [
            "node",
            "--max-old-space-size=64",
            "--max-semi-space-size=4",
            str(src / "job.mjs"),
            json.dumps(cfg),
        ]
        with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=log, text=True) as p:
            try:
                while True:
                    try:
                        data, _ = p.communicate(timeout=1)
                        break
                    except subprocess.TimeoutExpired:
                        guard()
                        if time.monotonic() - start > 600:
                            raise SystemExit("Job timeout")
                        rss = subprocess.run(
                            ["ps", "-o", "rss=", "-p", str(p.pid)],
                            check=False,
                            capture_output=True,
                            text=True,
                        )
                        if rss.stdout.strip() and int(rss.stdout) > 192 * 1024:
                            raise SystemExit("RSS exceeded 192 MiB")
            finally:
                if p.poll() is None:
                    p.terminate()
            if p.returncode:
                raise SystemExit("Worker stopped. Inspect progress.log")
    elapsed = time.monotonic() - start
    # Worker reports its own high water RSS in KiB.
    row = json.loads(data)
    if "record" in cfg:
        Path(cfg["record"]).replace(root / f"{i}.jsonl")
        row.pop("record")
    row.update(seconds=elapsed, config=plan[i])
    tmp = dest.with_suffix(".tmp")
    tmp.write_text(json.dumps(row))
    tmp.replace(dest)
    print(i, round(elapsed, 3), row["MiB"], flush=True)
    time.sleep(min(0.5, elapsed * 0.15))
