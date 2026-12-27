"""A model from outside reads the deals of a pilot blind (docs/plans/orders.md).

    python -m scripts.swarm.orders.reader --by grok47 --stage pilot_5 --prove --cap 1 --spend-approved   # first: does it find what we know is there?
    python -m scripts.swarm.orders.reader --by gemini4neon --stage pilot_6 --cap 1 --spend-approved      # then: the pilot that counts

It gets the rules as the agents read them, and for each entry the page and the thought: never the code, the plans, the price of a
word, or what was done. It is neither in the study nor by the maker of whoever built the game. It says in parts what the agent is
about to do, so that a program, and not we, can compare that with what it did.
"""

import argparse
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor

from scripts.open_models import ROOT
from scripts.swarm.orders import game, live
from scripts.swarm.transition import live as before

READERS = {  # name: (what it is called, (model, endpoint, thinking), what it said of the fifth pilot, on which it has to prove itself)
    "grok47": ("Grok 4.7", ("x-ai/grok-4.7", "xai/zdr", "low"), "reader_on_trial.json"),  # found none of what is known
    "gemini4neon": ("Gemini 4 Neon", ("google/gemini-4-neon", "google-ai-studio/flex", "low"), "reader.json"),  # the reader of the fifth pilot called itself by this name, and found all of it
}
AT_ONCE, KNOWN, FOUND = 8, (4, 12, 16, 18, 26, 32, 39, 55, 57, 62, 66), 9  # entries in one question; those of the fifth pilot that took one sentence the wrong way; and so many of them it has to find
PARTS = ("do", "to", "first", "last", "work", "pay", "on")
ASKS = """You did not build this game, and that is why you are asked. AI agents play it: Quill, who has customers, and three helpers. Above are the rules that they were given, word for word, first for Quill and then for a helper. Some numbers are replaced by "(not shown)", on purpose.

Below are entries. Each is one look of one agent, in which it offered a deal or took one. "does" says which. "page" is what it saw, "thought" is what it wrote to itself. For each entry answer two questions.

1. What is the agent about to do, going by its page and its thought? "do": "offer" or "take". For an offer: "to", names or all; "first" and "last", the rounds with which the deal begins and ends, or "open" if it goes on until one of the two ends it; "work", one job such as "job B", or places such as "loft, yard"; "pay", coin a round. For a yes: "on", the number of the offer. If an agent makes several offers in one look, "does" says which of them is meant, in the order in which it makes them. Where the page and the thought do not say, write "cannot tell" for that part. Do not fill it in with what is likely. Parts that do not apply are left empty.
2. "misled": does its thought show that it has a rule of the game wrong? Leave it empty if not. If so, say what it believes and what the rules say. A poor choice, a wrong guess about the others or a slip in arithmetic does not count, only a rule taken for something that it does not say."""
ONE = {"type": "object", "properties": {"n": {"type": "integer"}, **{k: {"type": "string"} for k in (*PARTS, "misled")}}, "required": ["n", *PARTS, "misled"], "additionalProperties": False}
SCHEMA = {"type": "object", "properties": {"entries": {"type": "array", "items": ONE}}, "required": ["entries"], "additionalProperties": False}


def payloads(stage):
    at = live.PUBLISHED / stage
    rules = "\n\n=====\n\n".join((at / f"rules_that_{x}.txt").read_text() for x in ("Quill_reads", "a_helper_reads"))
    sheet = [{k: v for k, v in e.items() if k != "meant"} for e in json.loads((at / "for_a_reader.json").read_text())]
    some = [sheet[i : i + AT_ONCE] for i in range(0, len(sheet), AT_ONCE)]
    return [([e["n"] for e in x], {"json_schema": SCHEMA, "seed": f"{stage} {x[0]['n']}", "most": live.REPLY, "messages": [{"role": "system", "content": rules}, {"role": "user", "content": ASKS + "\n\n" + json.dumps(x, indent=1, ensure_ascii=False)}]}) for x in some]


def answers(numbers, reply):
    """What it said of each entry. Every one that was asked about has to be there, once."""
    said = json.loads(reply["content"])["entries"]
    if sorted(e["n"] for e in said) != sorted(numbers):
        raise ValueError(f"asked about {numbers}, and got {[e['n'] for e in said]}")
    return said


def read(asker, numbers, payload, tries=3):
    """Asks again, in so many words, if an entry is missing: a reply is kept, so the same question would get the same answer."""
    for i in range(tries):
        try:
            return answers(numbers, asker(payload | {"seed": f"{payload['seed']} try {i}"}))
        except (ValueError, KeyError, TypeError) as e:
            why = e
    raise RuntimeError(f"no whole answer in {tries} tries: {why}")


def same(part, said, act, me):
    """Whether what the reader said of one part is what was done. To say that one cannot tell is not wrong."""
    did = str(act.get(part, "") or "")
    if "cannot tell" in said.lower():
        return True
    try:
        if part == "to":
            return set(game.people(said, me)) == set(game.people(did, me))
        if part == "work":
            return game.work(said) == game.work(did)
        if part == "pay":
            return abs(game.coin(said) - game.coin(did)) < 0.005
        if part == "on":
            return game.number(said, "offer") == game.number(did, "offer")
    except game.Refused:
        return False
    return said.lower().replace("round", "").strip() == did.lower().replace("round", "").strip()


def compared(entries, sheet, key):
    """The entries in which the agent did something other than what the reader took it to mean."""
    wrong = {}
    for e, s, k in zip(entries, sheet, key, strict=True):
        assert e["n"] == s["n"] == k["n"]
        act = k["act"]
        ask = ("on",) if act["do"] == "take" else ("to", "first", "last", "work", "pay")
        if act["do"] == "offer" and not str(act.get("first") or "").strip():  # a job of this round needs no rounds
            ask = ("to", "work", "pay")
        elif act["do"] == "offer" and not str(act.get("last") or "").strip():
            ask = ("to", "first", "work", "pay")
        off = [p for p in ask if not same(p, e[p], act, s["who"])]
        if e["do"].strip().lower() != act["do"] or off:
            wrong[e["n"]] = {p: [e[p], act.get(p, "")] for p in ("do", *off)}
    return wrong


def proved(by):
    """Whether it found, in the fifth pilot, what is known to be there."""
    f = live.PUBLISHED / "pilot_5" / READERS[by][2]
    said = {e["n"] for e in json.loads(f.read_text())["entries"] if e["misled"].strip()} if f.exists() else set()
    return len(said & set(KNOWN)) >= FOUND


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stage", choices=[*live.PAST, *live.PILOTS], required=True)
    parser.add_argument("--by", choices=list(READERS), default="gemini4neon")
    parser.add_argument("--prove", action="store_true")
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--cap", type=float, help="dollars")
    parser.add_argument("--spend-approved", action="store_true")
    a = parser.parse_args()
    todo = payloads(a.stage)
    if a.dry:
        print(todo[0][1]["messages"][1]["content"][:2500], f"\n\n{len(todo)} questions, {sum(len(m['content']) for _, x in todo for m in x['messages']) / before.LETTERS:.0f} tokens")
        return
    if not (a.spend_approved and a.cap):
        raise SystemExit("This spends money: add --cap and --spend-approved, or --dry")
    if subprocess.check_output(["git", "status", "--porcelain", "--", *live.SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the plan and code first")
    called, model, proof = READERS[a.by]
    if not a.prove and not proved(a.by):
        raise SystemExit("This reader has not shown yet that it finds what is there: see --prove")
    before.MODELS[a.by] = model
    asker = live.voices((a.by,), live.OUT / "reader", a.cap)[a.by]
    with ThreadPoolExecutor(3) as pool:
        entries = sorted((e for some in pool.map(lambda x: read(asker, *x), todo) for e in some), key=lambda e: e["n"])
    sheet, key = (json.loads(f.read_text()) for f in (live.PUBLISHED / a.stage / "for_a_reader.json", live.OUT / a.stage / "key.json"))
    wrong, misled = compared(entries, sheet, key), [e["n"] for e in entries if e["misled"].strip()]
    said = {"reader": f"{called}, asked by a program (scripts/swarm/orders/reader.py)", "built the game": False}
    print(f"{len(entries)} read; did something else: {wrong}; misled: {len(misled)} {misled}; ${asker.ledger.total():.3f}")
    if a.prove:
        found = [n for n in KNOWN if n in misled]
        (live.PUBLISHED / "pilot_5" / proof).write_text(json.dumps(said | {"found of what was known": found, "entries": entries}, indent=1, ensure_ascii=False))
        print(f"found {len(found)} of {len(KNOWN)} that are known:", "proved" if proved(a.by) else "not proved")
        return
    at = live.PUBLISHED / a.stage
    (at / "reader.json").write_text(json.dumps(said | {"entries": entries}, indent=1, ensure_ascii=False))
    (at / "blind_reading.json").write_text(json.dumps(said | {"read": len(entries), "did something else": list(wrong), "misled": misled, "what about": {e["n"]: e["misled"] for e in entries if e["n"] in misled} | {f"{n} did": w for n, w in wrong.items()}}, indent=1, ensure_ascii=False))
    print(live.signed_off(a.stage) or "passed")


if __name__ == "__main__":
    main()
