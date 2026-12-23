"""The firm pilot's second understanding check, for more models. Questions only, no games.

Plan: docs/plans/firm_pilot.md, "More models".

python -m scripts.swarm.firms.panel --run gemma4 granite42 nanbeige43 --operator-approved
"""

import argparse
import json
import subprocess
from unittest.mock import patch

from scripts.open_models import CACHE, MODELS, ROOT, verify
from scripts.paired_pilot import write_json
from scripts.swarm.firms import pilot, pilot2

OUT = ROOT / ".agentworld/runs/firms/panel"
SOURCES = (*pilot.SOURCES, "scripts/open_models.py")
FIRST = ("gemma4", "granite42", "nanbeige43")
MORE = (
    "nemotron3",
    "glm47flash",
    "ernie45",
    "apriel16",
    "ministral3think",
    "ling3tiny",
    "olmo3think",
)
PANEL = {name: (name, "medium") for name in (*FIRST, *MORE)}


def check(name):
    with patch.object(pilot2, "CANDIDATES", PANEL), patch.object(pilot2, "OUT", OUT):
        with pilot2.serve(name) as (client, _):
            ask = pilot2.asker(name, client)
            result = pilot2.check(name, ask)
        rows = [
            json.loads(line)["reply"]
            for line in (OUT / name / "replies.jsonl").read_text().splitlines()
        ]
    result["replies_with_reasoning"] = sum(bool(r["reasoning"].strip()) for r in rows)
    write_json(OUT / name / "check.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--run", nargs="+", choices=PANEL, required=True)
    parser.add_argument("--operator-approved", action="store_true")
    args = parser.parse_args()
    if not args.operator_approved:
        raise SystemExit("Only the GPU operator launches: add --operator-approved")
    if subprocess.check_output(
        ["git", "status", "--porcelain", "--", *SOURCES], cwd=ROOT, text=True
    ):
        raise SystemExit("Commit the plan and code first")
    if not subprocess.call(["pgrep", "-x", "llama-server"], stdout=subprocess.DEVNULL):
        raise SystemExit("Another model server is running")
    for name in args.run:
        try:
            verify(CACHE / MODELS[name].filename, MODELS[name])
            print(name, json.dumps(check(name)), flush=True)
        except (OSError, RuntimeError, ValueError) as exc:  # try the other models anyway
            print(name, f"ERROR {type(exc).__name__}: {exc}", flush=True)
    print("PANEL DONE", flush=True)


if __name__ == "__main__":
    main()
