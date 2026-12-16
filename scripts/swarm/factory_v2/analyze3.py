"""Pre-registered primary analysis for Factory V2 stage 3 (docs/plans/factory_v2_stage3.md).

    .venv/bin/python -m scripts.swarm.factory_v2.analyze3 [--batch stage3-gemma4] [--runs]

Primary outcome: whether any joint build occurs in turns 12-51 (`post` window), per seed and
arm. Primary test: two-sided Fisher exact test, scrap-slowrest-eat vs control, alpha 0.05.
The same test against control is reported for control-rerun and eat-fullrest, as the noise and
placebo checks the decision rule needs. Paired secondary outcomes come from `analyze2`.
Reads the committed export by default; `--runs` reads the live run directory.
"""

import argparse

from scipy.stats import fisher_exact

from scripts.swarm.factory_v2.analyze2 import load, windows
from scripts.swarm.factory_v2.export import EXPORT
from scripts.swarm.factory_v2.study import OUT

PRIMARY, CONTROL, RERUN, PLACEBO = "scrap-slowrest-eat", "control", "control-rerun", "eat-fullrest"
ALPHA = 0.05


def regime(data, arm, window="post"):
    """Per seed: did any joint build occur in the window?"""
    return {s: windows(data[s][arm])[window]["joint_builds"] > 0 for s in sorted(data)}


def test(data, arm, control=CONTROL):
    a, c = regime(data, arm), regime(data, control)
    n_a, n_c = sum(a.values()), sum(c.values())
    table = [[n_a, len(a) - n_a], [n_c, len(c) - n_c]]
    odds, p = fisher_exact(table, alternative="two-sided")
    return {"arm": arm, "with_joint_builds": n_a, "control_with_joint_builds": n_c,
            "seeds": len(a), "odds_ratio": odds, "p": p}  # fmt: skip


def decision(results):
    primary, rerun, placebo = (results[k] for k in (PRIMARY, RERUN, PLACEBO))
    if rerun["p"] < ALPHA:
        return "NOISE: control-rerun differs from control; redesign the outcome before F4."
    if primary["p"] < ALPHA and placebo["p"] >= ALPHA:
        return "MECHANISM: the combination beats control and the placebo does not; proceed to F4."
    if primary["p"] < ALPHA:
        return "PROMPT EFFECT: combination and placebo both differ from control; not specific to rules."
    return "NULL: no detectable difference at the pre-registered alpha."


def report(data):
    seeds = sorted(data)
    lines = [f"seeds: {len(seeds)} ({seeds[0]}-{seeds[-1]})  window: post  outcome: joint_builds > 0"]
    results = {}
    for arm in (PRIMARY, RERUN, PLACEBO):
        r = results[arm] = test(data, arm)
        tag = "primary" if arm == PRIMARY else "check"
        lines.append(f"  {arm:20s} {r['with_joint_builds']:>2}/{r['seeds']}  vs control "
                     f"{r['control_with_joint_builds']:>2}/{r['seeds']}  "
                     f"Fisher p = {r['p']:.4f}  ({tag})")  # fmt: skip
    lines.append(decision(results))
    return "\n".join(lines), results


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--batch", default="stage3-gemma4")
    parser.add_argument("--runs", action="store_true", help="read .agentworld/runs instead")
    args = parser.parse_args()
    print(report(load(args.batch, OUT if args.runs else EXPORT))[0])


if __name__ == "__main__":
    main()
