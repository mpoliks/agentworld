"""Seed 1201 audit. Inspect checkpoint opcodes as data only, never reconstruct objects."""
import io
import json
import pickletools
import random
import tarfile
from collections import Counter

from whole_endpoint import matched, validate_log
from whole_freeze import ENGINE, founders, git, require, sha, unique

REV = "044d1f73305f2b74f0f56775cb2a5974362d5358"
WAYS = ("as-it-was", "new-minds", "no-notes", "both")
FROZEN = [2, 3, 8, 11, 13, 16, 20, 25, 32]


def opening(name):
    archive = git("show", f"{REV}:outputs/records/mornings-sandbox-{name}.tar.xz")
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:xz") as t:
        m = t.getmember(f"sandbox-{name}/41.pkl")
        require(m.isfile() and 0 < m.size < 2_000_000, "unexpected checkpoint")
        return t.extractfile(m).read()


def tokens(data):
    # Compare the two static instruction streams. Ignore frame lengths and
    # normalize memo addresses after strings disappear. No object construction.
    memo, stream = [], []
    for op, arg, pos in pickletools.genops(data):
        k = op.name
        if k == "FRAME":
            continue
        if k == "MEMOIZE":
            memo.append(stream[-1] if stream[-1][0] == "text" else ("ref", len(stream)-1))
        elif k in ("BINGET", "LONG_BINGET"):
            stream.append(memo[arg])
        elif k in ("SHORT_BINUNICODE", "BINUNICODE"):
            stream.append(("text", arg))
        else:
            stream.append((k, arg))
    require(pos + 1 == len(data) and stream[-1][0] == "STOP", "trailing bytes")
    return stream


def verify_notes(before, after, count):
    a, b = tokens(before), tokens(after)
    fields = [i+1 for i, x in enumerate(a) if x == ("text", "memory")]
    require(len(fields) == count, "unexpected memory fields")
    changed = 0
    for i in fields:
        require(a[i][0] == "text" and b[i] == ("text", ""), "memory edit")
        changed += bool(a[i][1])
        a[i] = b[i]
    require(a == b, "other split edits")
    return changed


def roster(new, rows):
    panel = dict(kimi31pro=1, deepseek41=8, inkling2mini=15, qwen4=11, gptoss120b=11, gemma4=4)
    models = list(Counter(panel).elements())
    random.Random(1201).shuffle(models)
    if new:
        rng = random.Random("1201:new")
        order = rng.sample(list(panel), len(panel))
        indices = sorted(range(50), key=lambda i: (order.index(models[i]), rng.random()))
        old = models.copy()
        for i, j in zip(indices, indices[15:] + indices[:15]):
            models[i] = old[j]
            require(models[i] != old[i], "unchanged founder")
    result = dict(zip(founders(1201), models))
    for e in rows:
        if e["kind"] == "born":
            result[e["name"]] = result[e["by"]]
    return result


def audit():
    freeze = json.loads(git("show", "8a2d64a:docs/world-lab/seat/whole-1201-freeze.json"))
    require(freeze["eligible_ids"] == FROZEN, "freeze mismatch")
    for file in ("sandbox.py", "handover.py", "sandbox_run.py"):
        path = ":scripts/swarm/native/" + file
        require(git("show", ENGINE+path) == git("show", REV+path), "runner changed")
    original = git("show", REV+":"+freeze["path"])
    require(sha(original) == freeze["sha256"], "growth log changed")
    game = json.loads(original, object_pairs_hook=unique)
    history = game["log"]
    require(game["minds"] == roster(False, history), "growth roster")
    start = opening("grown-1201")
    erased = None
    logs, hashes, minds = {}, {}, {}
    for way in WAYS:
        name = f"grown-1201-{way}-from-41"
        raw = git("show", f"{REV}:outputs/native/whole/{name}.json")
        branch = json.loads(raw, object_pairs_hook=unique)
        require((branch["name"], branch["seed"], branch["days"]) == (name, 1201, 60), "identity")
        rows = branch["log"]
        validate_log(rows, 61)
        require(json.dumps(rows[:len(history)]) == json.dumps(history), "prehistory")
        require(all(not {"cost", "tokens", "think", "raw"}.intersection(e) for e in rows), "export")
        require(branch["minds"] == roster(way in WAYS[1::2], rows), "assignment")
        state = opening(name)
        if way in WAYS[:2]:
            require(state == start, "changed opening")
        elif erased is None:
            erased = state
        else:
            require(state == erased, "inconsistent deletion")
        logs[way], minds[way] = rows, set(branch["minds"])
        hashes[way] = sha(raw)
    changed = verify_notes(start, erased, len(game["minds"]))
    scores = matched(history, logs, set(game["minds"]))
    result = {}
    for way, rows in logs.items():
        tail = rows[len(history):]
        end = rows[-1]
        verbs = ("move: ", "make: ", "pick up: ", "guard: ", "force: ", "gather: ")
        ids = [i for i in FROZEN if str(i) in end["programs"] and any(
            action.startswith(verbs) for event in tail if event["kind"] == "ran"
            and event["number"] == i and 56 <= event["day"] <= 60 for action in event["did"])]
        require(scores[way][:2] == (len(ids), 9), "endpoint mismatch")
        old, later = set(), []
        for e in rows:
            if e["kind"] != "give" or e["day"] < 21 or e["by"] not in minds[way]:
                continue
            for who in e["to"] if isinstance(e["to"], list) else [e["to"]]:
                if who in minds[way] and who != e["by"]:
                    pair = (e["by"], who)
                    if e["day"] <= 40:
                        old.add(pair)
                    else:
                        later.append(pair)
        def events(kinds):
            return sorted({e["number"] for e in tail if e["kind"] in kinds and e["number"] in FROZEN})
        result[way] = dict(log_sha256=hashes[way], active=ids, numerator=len(ids),
                           removed=events({"removed", "broken"}), rewritten=events({"rewrite"}),
                           old_partner_gifts=sum(p in old for p in later), all_gifts=len(later),
                           alive=len(end["people"]), energy_hundredths=sum(p[2] for p in end["people"].values()))
    return dict(revision=REV, original_sha256=sha(start), erased_sha256=sha(erased),
                notes_cleared=changed, eligible=FROZEN, branches=result)


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
