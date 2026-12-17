"""Exercise a graceful interruption and restart in fresh scratch storage."""

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

with tempfile.TemporaryDirectory() as name:
    root = Path(name)
    plan = root / "trial.json"
    plan.write_text(json.dumps([{"seed": 93998, "T": 160}, {"seed": 93998, "T": 100000}]))
    cmd = [sys.executable, str(Path(__file__).with_name("run.py")), name, str(plan)]
    with subprocess.Popen(cmd) as child:
        for _ in range(500):
            if (root / "progress.log").exists() and "turn 5000" in (
                root / "progress.log"
            ).read_text():
                break
            time.sleep(0.01)
        (root / "STOP").touch()
        assert child.wait(timeout=10) != 0
    before = (root / "00000.json").read_bytes()
    assert not (root / "00001.json").exists()
    (root / "STOP").rename(root / "resumed")
    subprocess.run(cmd, check=True)
    assert (root / "00000.json").read_bytes() == before
    assert json.loads((root / "00001.json").read_text())["T"] == 100000
    print("PASS interruption and resume")
