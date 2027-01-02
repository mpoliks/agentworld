"""What each being had seen before a morning, for a world that was saved before beings remembered it. This spends nothing.

An Open World saved before `48bcc57` can be opened, but the lists of what its beings have seen begin empty. Two steps fill them from its own history:

    # 1. in a checkout of the code that the world was played with (for map 2102: c2340a3), with this file copied into it
    for d in $(seq 12); do python -m scripts.swarm.native.seen_before watch open-2102 $d WORKING_FOLDER PRESENT_OPEN_WORLD_PY; done
    # 2. with the present code
    python -m scripts.swarm.native.seen_before branch open-2102 13 WORKING_FOLDER open-2102-r

`watch` plays the days before that morning once more from the answers that were kept, given out in the order in which they came then. Nothing is sent to the models. Whenever the world looks at what a being
comes near, the present code's own `_record_sightings` notes it. Each day begins from its saved morning, and has to bring the same events and leave everybody at the
same place with the same things, or it stops. Only the order of acts of the same moment may differ, as it hung on which two answers came at once.
`branch` lays what was noted into a copy of the saved morning, in a folder of its own. The first history stays as it is.
"""

import ast
import copy
import dataclasses
import hashlib
import json
import pickle
import random
import shutil
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import pairwise
from pathlib import Path

from scripts.swarm.firms import hosted
from scripts.swarm.native import handover, live, open_world, sandbox_run
from scripts.swarm.native import hive_run as hr
from scripts.swarm.native.open_world import OpenWorld

TOOK = {}  # the tokens and the cost of the answer that counted, for each day, look and being
KNOWN = ("known_sites", "known_machines", "known_anomalies", "known_steles")


def present(path):
    """`_record_sightings` as the present code has it, for a class that does not have it yet."""
    made = next(n for n in ast.walk(ast.parse(Path(path).read_text())) if isinstance(n, ast.FunctionDef) and n.name == "_record_sightings")
    space = dict(vars(open_world))
    exec(compile(ast.Module([made], []), str(path), "exec"), space)  # noqa: S102 -- our own file
    return space["_record_sightings"]


def prices(path):
    """What a model's host asked for while the world was played, per million tokens: an answer is kept under a request that names the price, and prices change."""
    rows, found = [json.loads(line)["reply"] for line in path.read_text().splitlines()], Counter()
    rows = [r for r in rows if r.get("cost")]
    for a, b in pairwise(rows):
        whole = a["prompt_tokens"] * b["tokens"] - b["prompt_tokens"] * a["tokens"]
        if abs(whole) > 50_000:
            into, out = a["cost"] * b["tokens"] - b["cost"] * a["tokens"], a["prompt_tokens"] * b["cost"] - b["prompt_tokens"] * a["cost"]
            if into * whole > 0 and out * whole > 0:
                found[round(into / whole * 1e6, 3), round(out / whole * 1e6, 3)] += 1
    return [tuple(float(f"{x / 1e6:.9f}") * 1e6 for x in pair) for pair, n in found.most_common() if n > 1]


def kept(self, payload):
    """The answer as it was given, looked for at every price that was asked. Nothing is ever sent.
    When a day was begun again at a new price, there are two answers to one question; the history knows which one counted."""
    found = []
    for into, out in ((self.host.price_in, self.host.price_out), *self.prices):
        asked = copy.copy(self)
        asked.host = dataclasses.replace(self.host, price_in=into, price_out=out)
        text = json.dumps([asked.body(payload), payload["seed"]], sort_keys=True)
        got = self.kept.get(hashlib.sha256(text.encode()).hexdigest())
        if got:
            found.append(got)
    counted = TOOK.get(tuple(payload["seed"].split(":")[1:4]))
    for got in found:
        if counted in (None, (got["tokens"], got["cost"] or 0)):
            return got
    if found:
        return found[0]  # one that was cut off and asked again
    raise Other(f"{self.name} was not asked this: {payload['seed']}")


class Other(Exception):
    """What is played is not what was played."""


def in_order(looks, bunches, luck):
    """In place of the wait for whichever answer comes first: the one that came first then. Sometimes more than one was there at once, above all where a day was begun again,
    and these were taken by the hour. Which ones is not in the history, so it is tried. bunches: how likely it is that the next one was there too."""
    left = list(looks)

    def wait(flying, **_):
        by = {n: f for f, n in flying.items()}
        now = []
        while left and left[0]["by"] in by and (not now or (luck.random() < bunches and left[0]["hour"] >= now[-1]["hour"] and left[0]["by"] not in {e["by"] for e in now})):
            now.append(left.pop(0))
        if not now:
            raise Other(f"{left[0]['by'] if left else 'nobody'} had not been asked yet")
        done = {by[e["by"]] for e in now}
        for f in done:
            f.exception()
        return done, set(flying) - done

    return wait


def watch(name, day, folder, path, tries=40, seed=2102):
    """One day, from its own saved morning. What was seen is kept by itself."""
    saved, day = hr.OUT / f"sandbox-{name}", int(day)
    folder = Path(folder) / f"day{day}"
    for f in saved.glob("*/replies.jsonl"):
        (folder / f.parent.name).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, folder / f.parent.name / f.name)
    hosted.Asker.__call__ = kept
    note, near, seen = present(path), OpenWorld.come_near, {}

    def come_near(self, p):
        near(self, p)
        for k in KNOWN:
            setattr(self, k, seen[k])
        note(self, p)

    def act(self, name, x):
        said = acts(self, name, x)
        if name in self.people and not self.people[name].gone:
            come_near(self, self.people[name])  # what it has just measured, before it walks away
        return said

    acts, OpenWorld.come_near, OpenWorld.act = OpenWorld.act, come_near, act
    minds = sandbox_run.Minds(handover.OPEN_PANEL, handover.JUDGE, folder, 1000, seed)
    for r in minds.ask.values():
        r.most = OpenWorld.thinks
    for r in (*minds.ask.values(), minds.judged, minds.rates):
        r.prices = prices(r.path)
    minds.panel = handover.seats(seed, False, 50, handover.OPEN_PANEL)
    old = pickle.loads((saved / "days" / f"{day + 1}.pkl").read_bytes())  # our own files only
    TOOK.update({(str(e["day"]), str(e["look"]), e["by"]): (e["tokens"], e["cost"]) for e in old.log if e["kind"] == "look"})
    for go in range(int(tries)):
        bunches = (0, 1, 0.9, 0.97, 0.7, 0.5, 0.25, 0.1)[go % 8]
        seen.update({k: {} for k in KNOWN})
        w = OpenWorld(seed, people=50) if day == 1 else pickle.loads((saved / "days" / f"{day}.pkl").read_bytes())
        sandbox_run.call(w, minds)
        live.wait = in_order([e for e in old.log if e["kind"] == "look" and e["day"] == day], bunches, random.Random(go))
        try:
            with ThreadPoolExecutor(96) as pool:
                w.one_day(w, minds, pool, whole=True)
            if Counter(map(repr, w.log)) != Counter(map(repr, old.log)) or {n: (p.at, p.has) for n, p in w.people.items()} != {n: (p.at, p.has) for n, p in old.people.items()}:
                raise Other("the next morning is another one")
        except Other as e:
            print(f"day {day}, try {go + 1}: {e}", flush=True)
            continue
        (folder / "seen.pkl").write_bytes(pickle.dumps(seen))
        print(f"day {day}, try {go + 1}: the same {len(w.log)} events and the same next morning", flush=True)
        return
    raise SystemExit(f"day {day} could not be played again")


def together(days):
    """The days one after the other: what was seen last counts, but a look from afar does not take the place of a measurement."""
    out = {k: {} for k in KNOWN}
    for seen in days:
        for k in KNOWN:
            for who, things in seen[k].items():
                mine = out[k].setdefault(who, {})
                for thing, rec in things.items():
                    if not (k == "known_sites" and not rec["measured"] and mine.get(thing, {}).get("measured")):
                        mine[thing] = rec
    return out


def branch(name, morning, folder, to):
    w, morning = pickle.loads((hr.OUT / f"sandbox-{name}" / "days" / f"{morning}.pkl").read_bytes()), int(morning)  # our own files only
    if any(p.parent for p in w.people.values()):
        raise SystemExit("a copy knows what the one it was copied from had seen: this is not done here")
    for k, v in together([pickle.loads((Path(folder) / f"day{d}" / "seen.pkl").read_bytes()) for d in range(1, morning)]).items():
        setattr(w, k, v)
    for e in w.log:
        if e["kind"] == "combine" and e.get("outcome") in w.known_recipes.get(e["by"], ()):
            w.known_recipe_pairs.setdefault(e["by"], {})[e["outcome"]] = list(e["inputs"])
    out = hr.OUT / f"sandbox-{to}" / "days"
    if any(out.glob("*.pkl")):
        raise SystemExit(f"{to} has begun already")
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{morning}.pkl").write_bytes(pickle.dumps(w))
    print(f"{to} begins on the morning of day {morning}: {len(w.awake())} awake of {len(w.living())}")


if __name__ == "__main__":
    {"watch": watch, "branch": branch}[sys.argv[1]](*sys.argv[2:])
