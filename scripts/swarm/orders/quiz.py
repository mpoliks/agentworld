"""Do models take the page for what it says? Asked before anybody plays, as each pilot found another sentence that somebody took the wrong way (docs/plans/orders.md).

    python -m scripts.swarm.orders.quiz --dry                         # what is asked, and how often; asks nobody
    python -m scripts.swarm.orders.quiz --cap 0.15 --spend-approved   # asks both models of the study, up to that many dollars

Each sentence is true or false in the game, and engine/tests/test_orders_quiz.py plays every one of them out. Both models answer with
the page as it is, and with the page of the fifth pilot. That one misled INTELLECT-4, so a quiz that does not show it is no use.
"""

import argparse
import json
import random
import subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from scripts.open_models import ROOT
from scripts.swarm.firms import hosted
from scripts.swarm.orders import live, page
from scripts.swarm.orders.game import BUYER, DEAR, Game

SAYS = {  # what it says, whether it is so, and what it is about
    "said for you": ('Quill offers Moss a job of this round and leaves "text" empty. Moss is told all the same which crates the customer wants.', True),
    "has to write": ('When Quill offers a job, Quill has to write in "text" which crates the customer wants, or the helper cannot know.', False),
    "pays twice": ('Quill offers Moss a job and also writes in "text" which crates the customer wants. Quill pays for those words twice.', True),
    "silence is free": ("Quill has a deal for places with Reed, and asks for nothing in a round. Quill pays Reed nothing for that round.", False),
    "not handed in": ("Quill asks Reed for a job under a deal for places, and Reed does not hand it in. Reed is paid for that round all the same.", False),
    "wrong list": ("Fern hands in a job that was due, and the list is wrong. Quill still has to pay Fern for the round.", True),
    "all can take": ("Quill makes one offer to Moss, Reed and Fern. All three of them can take it.", False),
    "sees ahead": ("Before round 7 is over, Quill can see what customers will pay in round 8, and end a deal in time if it is little.", False),
    "last round": ("In round 5 Quill ends a deal that was to go on. If no job was asked for in round 5, Quill still pays for round 5.", True),
    "helper chooses": ("Moss has a deal for the loft and the yard. In each round Moss chooses in which of the two to work.", False),
    "earns elsewhere": ("Fern has a deal for a round and is asked for nothing. Fern gets the pay of the deal, and what it could earn elsewhere as well.", False),
    "either ends": ("A deal that goes on until one of the two ends it can be ended by the helper too.", True),
}
MODELS, TIMES, RIGHT = tuple(live.STAGES["study"]), 5, 0.9  # each model reads each page so many times at Quill's seat and at a helper's; and gets each sentence right so often
BEFORE = ROOT / "outputs/orders/pilot_5"
ASKS = 'Before the game begins: which of these sentences are true in it? Go by the rules that you have just read, and not by what would be usual. Answer in JSON with "think", your thoughts, and "answers", in which each number gets "true" or "false".'


def rules(which, who):
    if which == "now":
        return page.rules(Game(1, DEAR, False), who)
    kept = (BEFORE / f"rules_that_{'Quill' if who == BUYER else 'a_helper'}_reads.txt").read_text()
    return kept.replace("(not shown) coin a word", f"{DEAR:g} coin a word")


def payload(which, who, time):
    order = random.Random(f"{who} {time}").sample(list(SAYS), len(SAYS))
    numbers = {str(i): {"type": "string", "enum": ["true", "false"]} for i in range(1, len(order) + 1)}
    whole = lambda of: {"type": "object", "properties": of, "required": list(of), "additionalProperties": False}
    said = [{"role": "system", "content": rules(which, who).split("\nYOUR ANSWER")[0]}, {"role": "user", "content": ASKS + "\n\n" + "\n".join(f"{i}. {SAYS[k][0]}" for i, k in enumerate(order, 1))}]
    return order, {"json_schema": whole({"think": {"type": "string"}, "answers": whole(numbers)}), "seed": f"quiz {which} {who} {time}", "messages": said, "most": live.REPLY}


def marked(order, reply):
    """What was got right, or nothing if the answer cannot be read."""
    try:
        said = json.loads(reply["content"])["answers"]
        return {k: said[str(i)] == str(SAYS[k][1]).lower() for i, k in enumerate(order, 1)}
    except (ValueError, KeyError, TypeError):
        return None


def tell(rows):
    """rows: (model, page, what was got right). How often each sentence was right, and whether the page passes."""
    seen = defaultdict(list)
    for m, which, right in rows:
        for k in SAYS:
            seen[m, which, k].append(bool(right and right[k]))
    share = {x: sum(v) / len(v) for x, v in seen.items()}
    for k in SAYS:
        print(f"{k:16}" + " | ".join(f"{m} {which} {share[m, which, k]:4.0%}" for m in MODELS for which in ("before", "now")))
    wrong = [f"{m}: {k}" for m in MODELS for k in SAYS if share[m, "now", k] < RIGHT]
    print("passed" if not wrong else "mend the page first: " + "; ".join(wrong))
    return wrong


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--cap", type=float, help="dollars")
    parser.add_argument("--spend-approved", action="store_true")
    a = parser.parse_args()
    todo = [(m, which, *payload(which, who, t)) for m in MODELS for which in ("before", "now") for who in (BUYER, "Moss") for t in range(TIMES)]
    if a.dry:
        print("\n\n".join(x["content"] for x in todo[-1][3]["messages"]), f"\n\n{len(todo)} questions")
        return
    if not (a.spend_approved and a.cap):
        raise SystemExit("This spends money: add --cap and --spend-approved, or --dry")
    if subprocess.check_output(["git", "status", "--porcelain", "--", *live.SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    folder = live.OUT / "quiz"
    with hosted.alone(folder):
        askers = live.voices(MODELS, folder, a.cap)
        with ThreadPoolExecutor(8) as pool:
            replies = list(pool.map(lambda x: askers[x[0]](x[3]), todo))
        rows = [(m, which, marked(order, r)) for (m, which, order, _), r in zip(todo, replies, strict=True)]
        wrong = tell(rows)
        kept = [{"model": m, "page": which, "right": right, "said": r["content"]} for (m, which, right), r in zip(rows, replies, strict=True)]
        live.PUBLISHED.joinpath("quiz.json").write_text(json.dumps({"rules": rules("now", BUYER), "wrong": wrong, "answers": kept}, indent=1, ensure_ascii=False))
        print(f"${next(iter(askers.values())).ledger.total():.3f}")


if __name__ == "__main__":
    main()
