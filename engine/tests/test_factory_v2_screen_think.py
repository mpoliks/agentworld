"""Run in a fresh process: `use()` changes shared settings on purpose."""

import json
import subprocess
import sys

CHECK = """
import json
from scripts.swarm import run
from scripts.swarm.factory_v2 import interview as iv, screen, screen_think as st, stage3
snaps = iv.fixture(screen.PAUSED)
_, plain = screen.plan(snaps)
st.use()
_, cells = iv.plan(snaps)
changed = {k for a, b in zip(plain, cells) for k in b["payload"] if a["payload"].get(k) != b["payload"][k]}
f = stage3.server_flags(8)
print(json.dumps({"same": [c["id"] for c in plain] == [c["id"] for c in cells], "changed": sorted(changed),
 "game_tokens": stage3.SAMPLING["max_tokens"], "thinks": stage3.SAMPLING["chat_template_kwargs"],
 "slot": int(f[f.index("--ctx-size") + 1]) / int(f[f.index("--parallel") + 1]),
 "timeout": run.LocalConnection("x").timeout, "flags": f == iv.server_flags(8)}))
"""


def test_only_reasoning_and_its_room_change():
    out = json.loads(subprocess.check_output([sys.executable, "-c", CHECK], text=True))
    assert out == {"same": True, "changed": ["chat_template_kwargs", "max_tokens"], "game_tokens": 2800,
                   "thinks": {"enable_thinking": True, "reasoning_effort": "low"},
                   "slot": 8192, "timeout": 1500, "flags": True}  # fmt: skip
