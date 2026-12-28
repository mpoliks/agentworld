"""The saved mornings of the open worlds can be loaded and split (scripts/swarm/native/mornings.py)."""

import shutil
import subprocess

import pytest

from scripts.swarm.native import mornings
from scripts.swarm.native.sandbox import E

BOXED = shutil.which("unshare") and subprocess.run(["unshare", "-n", "-m", "-p", "true"], capture_output=True, check=False).returncode == 0


def state(w):
    return w.day, [(n, p.at, dict(p.has), p.awake, p.memory) for n, p in w.people.items()], [(k, dict(z.has), z.state) for k, z in w.programs.items()], w.rng.getstate()


def test_every_world_that_is_kept_can_be_opened_and_holds_no_costs():
    worlds = sorted(f.name.removeprefix("mornings-").removesuffix(".tar.xz") for f in mornings.KEPT.glob("mornings-*.tar.xz"))
    assert "sandbox-machines" in worlds and len(worlds) >= 8
    for x in worlds:
        days = sorted(mornings.held(x))
        w = mornings.load(x, days[-1])
        assert w.day == days[-1] and w.log == [] and not any(b"\x04cost" in r for r in mornings.held(x).values()), "what answers cost stays private"


@pytest.mark.skipif(not BOXED, reason="needs a machine on which the box can be closed")
def test_a_morning_can_be_split_and_only_what_is_done_parts_the_branches():
    a, b, c = (mornings.load("sandbox-machines", 41) for _ in range(3))
    assert state(a) == state(b) and a.programs[30].has[E] > 20000
    assert "I owe120e loan" in mornings.load("sandbox-machines", 42).people["Yomur"].memory, "a debt that is still open"
    c.act("Yomur", {"do": "gather"})
    for w in (a, b, c):
        w.end_day()
    assert state(a) == state(b) != state(c)
