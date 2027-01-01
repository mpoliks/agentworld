"""Let models live in the world with the machines made of anything. This spends money.

python -m scripts.swarm.native.anything_run --seed 1401 --days 40 --cap 3 --spend-approved

--cap is the most this run may spend, in dollars. Given again, the same command goes on where it stopped; with more --days it goes on longer.
The plan, and what is counted: docs/plans/anything.md
"""

import argparse
import subprocess

from scripts.swarm.native import handover, problems, sandbox_run
from scripts.swarm.native.anything import Anything
from scripts.swarm.native.bare_hands import BareHands
from scripts.swarm.native.crews import Crews
from scripts.swarm.native.crews_comprehension import LegendCrews
from scripts.swarm.native.free_words import FreeWords
from scripts.swarm.native.live import Live, LiveApart
from scripts.swarm.native.open_world import OpenWorld
from scripts.swarm.native.recorded import Recorded
from scripts.swarm.native.relays import Relays
from scripts.swarm.native.shared import Apart, Shared
from scripts.swarm.native.written import Written


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--days", type=int, required=True)
    parser.add_argument("--cap", type=float, required=True)
    parser.add_argument("--people", type=int, default=handover.PEOPLE, help="how many begin, a multiple of 50 in the same mix of models; the land and what lies in it grow with them")
    parser.add_argument("--again", default="", help="a letter for another run of the same seed, kept apart from the first")
    parser.add_argument("--written", action="store_true", help="the world in which marks can be put on anything solid")
    parser.add_argument("--recorded", action="store_true", help="the world in which everybody keeps two books; together with --written, a written world goes on with them")
    parser.add_argument("--ground", choices=("shared", "apart"), help="the world whose ground hangs together, or the same without that; the plan is docs/plans/shared_ground.md")
    parser.add_argument("--live", action="store_true", help="with --ground: time passes in the day, and everybody can answer at once; the plan is docs/plans/real_time.md")
    parser.add_argument("--words", choices=("free",), help="with --ground shared --live: words cost nothing and reach everywhere; the plan is docs/plans/free_words.md")
    parser.add_argument("--hands", choices=("bare",), help="with --words free: hands gather less energy, and no rule counts how many are there; the plan is docs/plans/bare_hands.md")
    parser.add_argument("--crews", action="store_true", help="with --hands bare: every body works by the hour, machines can walk and take orders; the plan is docs/plans/crews.md")
    parser.add_argument("--legend", action="store_true", help="with --crews: add the neutral transfer-field legend and uniform factual machine store rows (see docs/plans/phase2_coase.md)")
    parser.add_argument("--relays", action="store_true", help="with --crews: energy leaks, and relays take in what lies far apart; the plan is docs/plans/relays.md")
    parser.add_argument("--open-world", action="store_true", help="the Open World, by itself and with its own cast; the plans are docs/plans/open_world_v3.md and docs/plans/open_world_shootout.md")
    parser.add_argument("--think-scale", type=float, default=1.0, help="multiplier on thinking energy cost (default 1.0; e.g. 0.25 for the low-transaction-cost Coasean arm)")
    parser.add_argument("--spend-approved", action="store_true")
    a = parser.parse_args()
    if not a.spend_approved:
        raise SystemExit("This spends money: add --spend-approved")
    if problems.run("print(1 + 1)") != ("2\n", ""):
        raise SystemExit("Programs do not run here. With Docker: scripts/in_docker.sh")
    if subprocess.check_output(["git", "status", "--porcelain", "--", "docs/plans/anything.md", "docs/plans/shared_ground.md", "docs/plans/real_time.md", "docs/plans/free_words.md", "docs/plans/bare_hands.md", "docs/plans/crews.md", "docs/plans/phase2_coase.md", "docs/plans/agentic_economy_v2.md", "docs/plans/relays.md", "docs/plans/open_world_v3.md", "docs/plans/open_world_shootout.md", *sandbox_run.SOURCES], cwd=sandbox_run.ROOT, text=True):
        raise SystemExit("Commit the plan and the code first")
    if a.live and not a.ground:
        raise SystemExit("--live goes with --ground")
    if a.words and (a.ground != "shared" or not a.live):
        raise SystemExit("--words free goes with --ground shared --live")
    if a.hands and not a.words:
        raise SystemExit("--hands bare goes with --words free")
    if a.crews and not a.hands:
        raise SystemExit("--crews goes with --hands bare")
    if a.legend and not a.crews:
        raise SystemExit("--legend goes with --crews")
    if a.relays and (not a.crews or a.legend):
        raise SystemExit("--relays goes with --crews, and not with --legend")
    if a.open_world and (a.written or a.recorded or a.ground or a.live or a.words or a.hands or a.crews or a.legend or a.relays):
        raise SystemExit("--open-world goes by itself: it has all the others in it")
    if a.think_scale <= 0:
        raise SystemExit("--think-scale must be positive")
    think_tag = "" if a.think_scale == 1.0 else f"-think{round(a.think_scale * 100)}"
    name = f"{'relays-' if a.relays else ''}{'legend-' if a.legend else ''}{'crews-' if a.crews else ''}{'bare-' if a.hands else ''}{'free-' if a.words else ''}{'live-' if a.live else ''}{a.ground or 'written' if a.ground or a.written else 'recorded' if a.recorded else 'anything'}-{a.seed}{a.again}{think_tag}{f'-of-{a.people}' if a.people != handover.PEOPLE else ''}"
    if a.open_world:
        name = f"open-{name.removeprefix('anything-')}"
    cast = handover.OPEN_PANEL if a.open_world else handover.PANEL
    deal = handover.seats(a.seed, False, a.people, cast)
    world_cls = OpenWorld if a.open_world else (LegendCrews if a.legend else Relays if a.relays else Crews) if a.crews else BareHands if a.hands else FreeWords if a.words else {("shared", True): Live, ("apart", True): LiveApart, ("shared", False): Shared, ("apart", False): Apart}[a.ground, a.live] if a.ground else Recorded if a.recorded else Written if a.written else Anything
    sandbox_run.play(name, days=a.days, people=a.people, seed=a.seed, panel=cast, judge=handover.JUDGE, cap=a.cap, deal=deal, whole=handover.AGAIN, world=world_cls, think_scale=a.think_scale)
    handover.ended(name, a.days + 1)


if __name__ == "__main__":
    main()
