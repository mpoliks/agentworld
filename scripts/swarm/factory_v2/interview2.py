"""F8 step 1 with one clarified rule, for a model that failed the first comprehension gate.

Protocol: docs/plans/factory_v2_purpose.md, step 1a. Everything is `interview.py` unchanged, except
one added sentence in the game's rules. The surplus and no-role questions do not mention the game,
so they are the same requests, seeds included. Batches are named f8-ask2-<model>.

    python -m scripts.swarm.factory_v2.interview2 --launch gemma4 --operator-approved
    python -m scripts.swarm.factory_v2.interview2 --score gemma4
"""

import argparse
import json

from scripts.swarm.factory_v2 import interview as iv

OLD = "produce one item."
NEW = "produce one item. Each make is your one action for the turn, whatever your energy."
SOURCE = "scripts/swarm/factory_v2/interview2.py"
first_snapshots, first_folder = iv.snapshots, iv.folder


def clear(system):
    if system.count(OLD) != 1 or NEW in system:
        raise ValueError("The rules text is not the one this was written for")
    return system.replace(OLD, NEW)


def snapshots(model, out=iv.OUT):
    snaps, read = first_snapshots(model, out)
    return {k: {a: (clear(s), seen) for a, (s, seen) in v.items()} for k, v in snaps.items()}, read


def folder(model, out=iv.OUT):
    return out / f"f8-ask2-{model}"


def use_clear_rules():
    """Point the first version's runner and scorer at the clarified text and the new batches."""
    iv.snapshots, iv.folder = snapshots, folder
    if SOURCE not in iv.SOURCES:
        iv.SOURCES = (*iv.SOURCES, SOURCE)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--launch", choices=iv.GAMES)
    action.add_argument("--score", choices=iv.GAMES)
    parser.add_argument("--operator-approved", action="store_true")
    args = parser.parse_args()
    use_clear_rules()
    if args.launch:
        iv.launch(args.launch, args.operator_approved)
    else:
        print(json.dumps(iv.score(iv.structured(iv.load(args.score))), indent=2))


if __name__ == "__main__":
    main()
