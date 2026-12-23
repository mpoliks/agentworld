"""Run the model screen on Olmo 3, whose built-in chat template our server cannot read.

The template treats a missing `tools` list as a list, so the server stops while loading it.
`olmo3.jinja` is the same template with `tools is none` written as `not tools`, and `tools is not
none` as `tools`. We never send tools, so the text the model sees is what the template intended.

    python -m scripts.swarm.factory_v2.screen_olmo --questions --operator-approved
    python -m scripts.swarm.factory_v2.screen_olmo --game 701
    python -m scripts.swarm.factory_v2.screen --score olmo3
"""

import argparse
import sys
from pathlib import Path

from scripts.swarm import run
from scripts.swarm.factory_v2 import interview as iv
from scripts.swarm.factory_v2 import screen, stage3

SOURCE = "scripts/swarm/factory_v2/screen_olmo.py"
TEMPLATE = Path(__file__).with_name("olmo3.jinja")


def flags(agents):
    return [*run.server_flags(agents), "--chat-template-file", str(TEMPLATE)]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--questions", action="store_true")
    action.add_argument("--game", type=int, choices=screen.GAMES)
    parser.add_argument("--operator-approved", action="store_true")
    args = parser.parse_args()
    iv.server_flags = stage3.server_flags = flags
    if args.questions:
        screen.use()
        iv.SOURCES = (*iv.SOURCES, SOURCE, str(TEMPLATE.relative_to(iv.ROOT)))
        iv.launch("olmo3", args.operator_approved)
        return
    seed = str(args.game)
    sys.argv = ["stage3", "--model", "olmo3", "--smoke", "--seeds", seed, "--batch", f"screen-game-olmo3-{seed}"]
    stage3.main()


if __name__ == "__main__":
    main()
