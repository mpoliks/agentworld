"""Integration tests with the actual Linux program runner. No model clients."""
import json
import sys

import pytest

from scripts.swarm.native.open_world import OPEN_BOX_MOST, OpenWorld
from scripts.swarm.native.sandbox import E

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="requires Linux unshare")


def setup_machine(seed, code, well=False):
    w = OpenWorld(seed, people=50)
    a, b = w.awake()[:2]
    a.at = next(at for at, s in w.sites.items() if s.get("deep")) if well else (25, 25)
    b.at = a.at
    for p in (a, b):
        w.bring(p, E, 5000)
    action(w, a, "place", what="fixture", text="import json\n" + code)
    z = w.programs[max(w.programs)]
    w.bring(z, E, 5000)
    z.body["copper"] = 2400
    w.made["copper"] += 2400
    z.does["wire"] = 1.0
    return w, a, b, z


def action(w, p, verb, to="", what="", text=""):
    result = w.act(p.name, {"do": verb, "to": to, "what": what, "units": 1, "text": text})
    assert not result.startswith("Not done"), result


def test_ledger_roundtrip_and_overflow():
    w, _a, _b, z = setup_machine(5301, """
n = json.loads(here['keeps'])[0] + 1 if here['keeps'] else 1
size = 12000 if n <= 2 else 16500
ledger = json.dumps([n, 'x' * (size - len(json.dumps([n, ''])))])
acts = [dict(do='say', to=here['by'], text=str(i)) for i in range(35)]
print(json.dumps(dict(keeps=ledger, acts=acts)))""")
    assert OPEN_BOX_MOST == 64000
    for n in (1, 2):
        w.end_day()
        assert not z.wrong, z.wrong
        assert len(z.state) == 12000 and json.loads(z.state)[0] == n
        assert len(z.came) == 35 and all("not done" not in s for s in z.came)
    old = z.state
    w.end_day()
    assert "16500" in z.wrong and z.state == old
    assert any("exceeded" in m.get("text", "") for m in z.mail)
    w.audit()


def test_vault():
    w, a, b, z = setup_machine(5302, """
acts = []
for r in here['writings']:
    if r['held'] and len(set(r['hands'])) >= 2:
        acts = [dict(do='give', to=here['by'], what='energy', units=1),
                dict(do='give', to=here['by'], what=r['name'])]
print(json.dumps(dict(acts=acts)))""")
    w.bring(a, "clay", 500)
    action(w, a, "write", "new", "clay", "receipt")
    action(w, a, "give", z.name, "writing 1")
    w.run_programs()
    assert not z.wrong and not z.came and w.writings[1].holder == z.name
    action(w, a, "take", z.name, "writing 1")
    action(w, a, "give", b.name, "writing 1")
    action(w, b, "sign", "writing 1", text="witness")
    action(w, b, "give", z.name, "writing 1")
    before = a.has[E]
    w.run_programs()
    assert not z.wrong and a.has[E] + a.leaked == before + 100 and w.writings[1].holder == a.name
    w.audit()


def test_drought():
    w, a, b, z = setup_machine(5303, """
dry = any(e['event']=='regional_desiccation' and e['severity'] >= .7 for e in here['events'])
acts = [dict(do='give', to=here['wired'][0]['name'], what='energy', units=1)] if dry and here['depth'] > 1 else []
print(json.dumps(dict(acts=acts)))""", well=True)
    x, y = a.at
    b.at = (x + (6 if x + 6 < w.size else -6), y)
    b.lets[z.n] = {E: 100}
    before = b.has[E]
    w.run_programs()
    assert not z.wrong and b.has[E] + b.leaked == before
    before = b.has[E]
    w.world_events = [{"event": "regional_desiccation", "at": list(a.at), "radius": 9,
                       "until": w.day + 1, "severity": 0.75}]
    w.run_programs()
    assert not z.wrong and b.has[E] + b.leaked == before + 88, (z.wrong, z.came)
    w.audit()


def test_marked_clearing():
    w, a, b, z = setup_machine(5304, """
ok = here['marks'].get('disc') == here['by'] and here['holds'].get('disc', 0) > 0
acts = [dict(do='take', to=q['name'], what='energy', units=3)
        for q in here['wired'] if ok and q['may_take'].get('energy',0) >= 3]
print(json.dumps(dict(acts=acts)))""")
    b.at = (31, 25)
    b.lets[z.n] = {E: 300}
    w.bring(a, "copper", 500)
    action(w, a, "make", "1 copper", "disc", "seal: copper disc")
    before = b.has[E]
    w.run_programs()
    assert not z.wrong and b.has[E] + b.leaked == before
    action(w, a, "give", z.name, "disc")
    before = b.has[E]
    w.run_programs()
    assert not z.wrong and b.has[E] + b.leaked == before - 300, (z.wrong, z.came)
    assert w.taken[z.name, b.name, E] == 300
    w.audit()
