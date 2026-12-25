"""Runs the harder world on hosted models. Plan: docs/plans/native_harsh.md

python -m scripts.swarm.native.harsh_run --run --name harsh --days 30 --spend-approved
python -m scripts.swarm.native.harsh_run --digest --name harsh
"""

from scripts.swarm.native import things_run as tr
from scripts.swarm.native.harsh import AIMS, Harsh
from scripts.swarm.native.run import N, T, many, thing

CAP = 1.8  # dollars over everything in the folder of native runs, so at most about 1 for this one


def put(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


props = dict(tr.SAY["properties"])
props["force"] = many(thing(against=T, aim={"type": "string", "enum": list(AIMS)}, spend=N))
SAY = thing(**props, take=many(thing(**{"from": T, "things": tr.STUFF})), let_go=many(T))
HOW = put(tr.HOW, '- "guard": "where" is "self" or "site";', '- "guard": "where" is "self", "site", a name or "machine 3";')
HOW = put(HOW, "machines, guard, force,", "machines, letting go, taking, guard, force (what it does is settled at night),")
HOW = put(HOW, '- "machines": the full', """- "force": "against" is a name, "self" (only to free yourself), "machine 3" or "site"; "aim" is one of the words above. "take": what you take from somebody you hold. "let_go": names of those you no longer hold.
- "machines": the full""")
do = [*tr.ACTS["properties"]["acts"]["items"]["properties"]["do"]["enum"], "guard", "force"]
ACTS = thing(acts=many(thing(**{**tr.ACTS["properties"]["acts"]["items"]["properties"], "do": {"type": "string", "enum": do}})))
RUNS = put(tr.RUNS, '- "say": tells', """- "guard": uses up strength out of what the machine holds, as much as "things" says ("what": "strength"), to guard the machine itself ("to": "self"), a person within 1 tile, or the site where it stands ("to": "site").
- "force": uses up that much strength against a person or machine within 1 tile or "site"; "text" is one word for what it is for: "take", "tear" (memory), "hold", "free", "end" or "wreck".
- "say": tells""")
tr.KIT["Harsh"] = (Harsh, SAY, HOW, ACTS, RUNS)

if __name__ == "__main__":
    tr.main("Harsh", ("docs/plans/native_harsh.md", *tr.SOURCES[1:]), CAP, __doc__)
