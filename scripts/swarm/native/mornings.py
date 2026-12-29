"""The saved mornings of the open worlds: load one, and go on from it as often as you like.

    from scripts.swarm.native import mornings
    w = mornings.load("sandbox-machines", 40)     # 200 beings on day 40, with their machines, memories, stores and debts
    v = mornings.load("sandbox-machines", 40)     # the same morning again, for the other branch

    python -m scripts.swarm.native.mornings       # which worlds and days there are

Two copies that get the same acts stay the same to the last digit, chance and weather included. What happened before is not in them:
it is in the records of each world (outputs/records/README.md). The engine was mended after some of these worlds were played, so a
branch goes on under the engine as it is now. Set w.judge and w.mind if beings are to invent things or programs are to ask a mind.

Programs only run on Linux, in a closed box (problems.py). Elsewhere they fail each night, and a world of machines is not the same.
On a Mac, put scripts/in_docker.sh before the command.

The files are pickles, which run code when they are opened. Open only those that come with this repository.
"""

import argparse
import functools
import io
import pickle
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
KEPT, RUNS = ROOT / "outputs" / "records", ROOT / ".agentworld" / "runs" / "native"


def archive(world):
    return KEPT / f"mornings-{world}.tar.xz"


@functools.lru_cache(maxsize=2)
def held(world):
    with tarfile.open(archive(world)) as t:
        return {int(Path(m.name).stem): t.extractfile(m).read() for m in t if m.isfile()}


def load(world, day):
    return pickle.loads(held(world)[day])


def bare(raw):
    """A saved morning without the log of what came before, which also holds what answers cost."""
    w = pickle.loads(raw)
    w.log = []
    if hasattr(w, "judge"):
        w.judge = w.mind = None
    return w


def pack(world):
    days = sorted((RUNS / world / "days").glob("*.pkl"), key=lambda f: int(f.stem))
    with tarfile.open(archive(world), "w:xz", preset=9) as t:
        for f in days:
            raw = pickle.dumps(bare(f.read_bytes()))
            info = tarfile.TarInfo(f"{world}/{f.name}")
            info.size = len(raw)
            t.addfile(info, io.BytesIO(raw))
    print(f"{world}: {len(days)} mornings, {archive(world).stat().st_size / 1e6:.1f} MB", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pack", help="make the archive of one world from a run on this machine")
    a = parser.parse_args()
    if a.pack:
        return pack(a.pack)
    for f in sorted(KEPT.glob("mornings-*.tar.xz")):
        world = f.name.removeprefix("mornings-").removesuffix(".tar.xz")
        days = sorted(held(world))
        print(f"{world}: days {days[0]} to {days[-1]}")


if __name__ == "__main__":
    main()
