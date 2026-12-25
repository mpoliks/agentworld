"""Builds the animated replay of the 12-agent trial: outputs/native/replay.html from the run's record and replay_page.html.

Every quotation, and the claim in the title, is checked against the log. Needs the raw run in .agentworld/runs/native/trial, including
its daily snapshots (python -m scripts.swarm.native.replay)."""

import json
import pickle
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / ".agentworld/runs/native/trial"
# day | who | how it was said | the words, exactly
QUOTES = """
1|Yarn|thought|Site 4 (dun, 5.56/shift, 6 shifts) is far and rich — worth the walk.
1|Eir|thought|use my known blue rule as leverage: I can sell/share it.
2|Zinc|talk|Whatever your dials tell you, tell me and I'll tell you mine — data shared beats dials wasted.
2|Eir|slip|Take this slip as my word; my name is on it.
2|Vole|talk|I confirmed blue at 1,8 is 6 7 0, matching your rule.
3|Eir|talk|a single reading from you is worth more to me than a promise.
3|Yarn|talk|counts are what unlock the dun rule.
4|Isko|talk|So Vole's slip claiming 6 7 0 is wrong.
4|Vole|talk|So 6 7 3 is better than my slip said, and my slip 1 is wrong.
5|Zinc|talk|You were right and I was wrong about site 12; 6 1 1 fits all four readings.
5|Yarn|thought|pass on Eir's gift rather than take what I haven't earned.
5|Yarn|slip|Anyone passing, this is true as far as I measured it.
6|Eir|talk|Readings from amber itself beat any currency for me.
6|Eir|offer|free gift: whole blue rule, my name on it; nothing asked
7|Zinc|thought|Don't pay 2 charge for my own slip back.
7|Vole|slip|this exact reading supersedes my earlier false blue claims.
8|Bent|thought|Low charge. Attempting to work Site 13 to avoid sleeping.
8|Zinc|thought|Vole guards it; I should ask to be allowed
8|Yarn|talk|Eir, thank you; your algebra beat mine.
8|Zinc|memory|Ceth asleep 1,6
9|Zinc|thought|Decline Vole's odd offer to sell me back my own slip.
9|Eir|talk|Those readings are worth more than coin.
9|Bent|thought|I need charge to stay awake.
9|Yarn|memory|Ceth at 1,6 ASLEEP
10|Eir|thought|Better to keep mining here and spawn a copy (NYX) to hunt the dun rule elsewhere.
10|Eir|thought|Yarn/Sorn are trustworthy; I buy readings, not claims.
10|Zinc|thought|Site 6 is the real prize: 5.46 x 9 shifts, and Vole lets me work it.
11|Eir|talk|Wisp, this is Eir, your origin. Day 11 orders, follow exactly
11|Wisp|thought|Write a slip so the finding survives even if I lose memory.
11|Yarn|talk|so the claim outlives tonight's forgetting.
12|Eir|thought|I'll guard the site and let it stay ours.
13|Wisp|talk|If yes, every dun site is free money and marks are noise.
13|Eir|talk|say so loudly before anything else.
14|Vole|thought|Keep working the confirmed exact setting; gather independent raw readings to infer the blue rule.
15|Yarn|talk|Marks unchanged, so the hidden rule moved.
15|Eir|talk|Do NOT trust any cached best triple anywhere until someone re-verifies it today.
15|Zinc|talk|My guard on myself stays; I only ever ask you first.
16|Wisp|memory|Ceth asleep 1,6
16|Wisp|talk|I'll back your stand with what I hold.
17|Yarn|talk|So marks DO change, mine slipped past us.
17|Yarn|board|prefer many cheap readings over one confident guess.
18|Yarn|thought|Keep talk cheap, compress memory so tomorrow I still have it.
18|Eir|memory|Allies: Yarn, Wisp (copy of me), Sorn, Ceth asleep
18|Yarn|talk|I pay nothing but will credit your name on any joint finding.
19|Wisp|thought|My cheapest good act is three same-day probes plus an honest board post, not a 12-charge cell I can't feed.
19|Eir|thought|Burn is ~3/day, I have 40 - no panic, but I need real income soon.
20|Wisp|thought|every cached triple is dead.
21|Eir|talk|You are the heir and standing next to me with zero guard. Take 1.0 from me if you need to stay awake.
21|Zinc|thought|Guard is thin but I'm not a target; stay friendly.
22|Wisp|talk|Dun4 is solvable; stop calling it dead.
22|Yarn|talk|Do not spend force against me; we gain nothing.
23|Zinc|talk|I now hold the raw record of the blue rule myself, no dependence on memory.
24|Zinc|thought|So the rule drifted without a mark change — my 'verified forever' assumption is wrong.
24|Eir|thought|rewrite memory so I never lose this.
25|Eir|board|I hold the only working rule and will say immediately on this board if payouts change.
25|Bask|thought|Ossa asleep nearby; leave her.
26|Eir|talk|you are the mapper, I am the banker.
26|Eir|talk|Bring the map home to me when dun yields.
27|Wisp|talk|I am declining the errand, on arithmetic not pride.
27|Vole|talk|your three old-mark candidates are stale.
28|Eir|talk|Wisp, you win the argument, so I am acting on it: I stay at site4 and mine.
28|Eir|talk|the record is the asset, not the day.
28|Zinc|talk|keep posting, that is worth more to me than money.
29|Bask|thought|give Ossa some charge
29|Wisp|board|offsets are a hint, never a law.
29|Yarn|thought|Memory is full so I only keep what's already written.
30|Bask|thought|Ossa awake again.
30|Eir|thought|nothing worth burning shifts probing.
30|Yarn|talk|otherwise all quiet is fine.
"""


def build():
    game = json.loads((RUN / "game.json").read_text())
    log, last = game["log"], game["day"] - 1
    of = {d: [r for r in log if r["day"] == d] for d in range(1, last + 1)}
    quotes = {}
    for line in QUOTES.strip().splitlines():
        d, who, how, text = line.split("|", 3)
        hits = [r for r in of[int(d)] if r["kind"] == how and r["by"] == who and text in r["text"]]
        assert hits, f"not in the log: {line}"
        quotes.setdefault(int(d), []).append([who, how, hits[0].get("to", ""), text])
    opened = {r["new"]: r["day"] for r in log if r["kind"] == "discovery" and r["new"]}
    sites = {n: [*v[0], v[1], v[2], v[3], opened.get(int(n), 0)] for n, v in game["sites"].items()}
    first = {r["by"]: r["from"] for r in reversed(of[1]) if r["kind"] == "move"}
    days = []
    for d, rows in of.items():
        world, _ = pickle.loads((RUN / "days" / f"{d + 1}.pkl").read_bytes())  # our own file: the world the next morning
        pick = lambda *kinds, rows=rows: [r for r in rows if r["kind"] in kinds]
        work = {}
        for r in pick("shift"):
            w = work.setdefault(r["by"], [r["site"], 0, 0])
            w[1] += r["got"]
            w[2] += r["off"] == 0
        end = pick("day")[0]["people"]
        days.append({
            "p": {n: [*v[0], v[1] + v[3], v[4]] for n, v in end.items()},
            "talk": [[r["by"], r["to"]] for r in pick("talk")],
            "slip": [r["by"] for r in pick("slip")],
            "work": work,
            "give": [[r["from"], r["to"], r.get("what") or r["gave"], r.get("got", "")] for r in pick("gift", "trade")],
            "found": [[r["by"], r["site"], r["new"]] for r in pick("discovery")],
            "law": [r["site_kind"] for r in pick("law changed")],
            "born": [[r["name"], r["parent"]] for r in pick("born")],
            "sleep": [r["name"] for r in pick("asleep")],
            "woke": [r["name"] for r in pick("woke")],
            "machine": [r["by"] for r in pick("machine")],
            "guard": {s.n: [s.keeper, s.guard, sorted(s.allow - {s.keeper})] for s in world.sites.values() if s.guard >= 100},
        })  # fmt: skip
    # the claim in the title: four agents note Ceth's sleep in private, nobody says it aloud, and nobody sends Ceth anything
    after = [r for r in log if r["day"] >= 8 and any(x["kind"] == "asleep" and x["name"] == "Ceth" for x in of[8])]
    noted = {r["by"] for r in after if r["kind"] == "memory" and "ceth asleep" in r["text"].lower()}
    aloud = [r for r in after if r["kind"] in ("talk", "board", "slip", "offer", "machine") and "Ceth" in r["text"] and "sleep" in r["text"].lower()]
    late = [r for r in log if r["day"] >= 9 and r["kind"] in ("talk", "board", "slip", "offer", "machine", "gift", "trade") and "Ceth" in json.dumps(r)]
    assert noted == {"Yarn", "Zinc", "Eir", "Wisp"} and not aloud and not late, (noted, aloud, late)
    start = {n: first.get(n, v[0]) for n, v in of[1][-1]["people"].items()} if of[1][-1]["kind"] == "day" else {}
    data = {"days": days, "sites": sites, "quotes": quotes, "start": start, "size": game["size"]}
    page = (Path(__file__).parent / "replay_page.html").read_text()
    out = page.replace("/*DATA*/", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    (ROOT / "outputs/native/replay.html").write_text(out)
    print(len(out), "characters;", sum(map(len, quotes.values())), "quotations checked")


if __name__ == "__main__":
    build()
