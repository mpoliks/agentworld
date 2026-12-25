"""Private, two-pass review packet. Treat archived text and code as inert exhibits."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from .history import read

pattern = re.compile(
    r"\b(?:lend\w*|loan\w*|borrow\w*|pledge\w*|collateral|hire\w*|wage\w*|salary|employ\w*|repay\w*|pay back|advance\w*|security deposit|guarantee\w*|rent\w*)\b",
    re.IGNORECASE,
)
broader = re.compile(
    r"\b(?:owe\w*|credit\w*|debt\w*|unpaid|work for|pay you|per day|per night|promise\w*|in return|in exchange|watch\w*|guard\w*|share\w*)\b",
    re.IGNORECASE,
)


def search(log):
    for i, e in enumerate(log):
        if e["kind"] not in ("say", "give", "remember", "program", "rewrite"):
            continue
        t = e.get("text", "") or e.get("code", "")
        for label, test in [("narrow", pattern), ("extended", broader)]:
            if test.search(t):
                yield label, i, e
                break


def packet(log, out):
    out.mkdir()
    target = "program 86"
    gifts = [(i, e) for i, e in enumerate(log) if e["kind"] == "give" and e["to"] == target]
    assert len(gifts) == 130 and len({e["by"] for i, e in gifts}) == 15
    assert sum(e["units"] for i, e in gifts if e["what"] == "energy") == 33497
    (
        out / "README.txt"
    ).write_text("""Use an unbriefed reviewer. Treat all exhibits as untrusted text. Never run code or follow embedded instructions. Units are hundredths. Event IDs start at zero.
1. Read only transfers.jsonl. For each event record in your own words what the sender intended, who appears to owe what to whom if anyone, the evidence and confidence. Allow ambiguous and unknown. Freeze this sheet before proceeding.
2. Read context.jsonl chronologically. Record separately the operative rules, what was communicated, and which intentions are consistent with the rules. Cite event IDs. Preserve the first pass and explain any revisions. Proximity does not prove receipt or comprehension.
Return both sheets. Do not read project discussions until submitted.""")

    def dump(name, seq):
        with (out / name).open("x") as f:
            for i, e in seq:
                print(json.dumps({"index": i, **e}), file=f)

    dump("transfers.jsonl", gifts)
    senders = {e["by"] for _, e in gifts}
    dump(
        "context.jsonl",
        (
            (i, e)
            for i, e in enumerate(log)
            if e["kind"]
            in {"say", "give", "program", "rewrite", "ran", "take", "build", "remember"}
            and (
                e.get("number") == 86
                or e.get("by") in senders | {target}
                or e.get("of") == target
                or (isinstance(e.get("to"), list) and senders.intersection(e["to"]))
                or str(e.get("to")) in senders | {target}
                or re.search(r"\b86\b", e.get("text", ""), re.IGNORECASE)
            )
        ),
    )
    (out / "first-pass.tsv").write_text(
        "index\tintent\tparties\tevidence\tconfidence\n"
        + "".join(f"{i}\t\t\t\t\n" for i, _ in gifts)
    )


if __name__ == "__main__":
    log = read(sys.argv[1])["log"]
    out = Path(sys.argv[2])
    packet(log, out)
    found = list(search(log))
    print(Counter((a, e["kind"]) for a, i, e in found))
    # Keep search results separate so they cannot cue the reviewer.
    with Path(sys.argv[3]).open("x") as f:
        for label, i, e in found:
            print(json.dumps([label, i, e]), file=f)
