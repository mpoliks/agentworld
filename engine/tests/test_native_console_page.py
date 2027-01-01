"""The viewer in a folder that needs no server (console_page.py)."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from scripts.swarm.native import console_page
from scripts.swarm.native.console_archive import Archive, answer

WHOLE = Path(__file__).resolve().parents[2] / "outputs" / "native" / "whole"
STORY = WHOLE / "free-live-shared-1600.json"


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    out = tmp_path_factory.mktemp("page")
    console_page.build(out, [(STORY, "Map 1600")], "A world")
    return out


def test_nothing_on_the_page_needs_the_root_of_a_server(page):
    for f in [page / "index.html", *(page / "world_lab").glob("*.js")]:
        assert not re.search(r"['\"`(]/world_lab/", f.read_text()), f.name
    html = (page / "index.html").read_text()
    assert html.index("static.js") < html.index("world_lab/"), "the files must answer before the page asks"
    assert "<title>A world</title>" in html
    assert "Start a new demo" not in (page / "world_lab" / "hud.js").read_text()


def test_every_address_the_page_uses_is_in_the_folder(page):
    used = set(re.findall(r"['\"`]((?:\./)?world_lab/[\w/.-]+\.\w+)['\"`]", (page / "index.html").read_text()))
    assert used
    assert not [u for u in used if not (page / u).exists()]


def test_neither_thoughts_nor_costs_are_on_the_page(page):
    for f in (page / "data").rglob("*.json"):
        assert not re.search(r'"(cost|think|reasoning|cost_ledger|provider)":', f.read_text()), f.name


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_the_files_answer_as_the_server_does(page, tmp_path):
    """The same questions, once to the archive and once to static.js."""
    asked = [
        ("agents", {}), ("pages", {}), ("page", {"page": "1"}), ("book", {"agent": "Usk"}), ("day", {"day": "7"}), ("machine", {"number": "2"}),
        ("talk", {"agent": "Usk"}), ("talk", {"agent": "Usk", "with": "Vint"}), ("talk", {"day": "3", "kind": "say,wrote"}), ("talk", {"q": "COPPER", "offset": "20", "limit": "15"}), ("talk", {"kind": "give", "limit": "1000"}), ("talk", {"kind": "orders"}),
    ]  # fmt: skip
    script = tmp_path / "ask.mjs"
    script.write_text(f"""
import {{ readFileSync, existsSync }} from 'node:fs';
globalThis.window = globalThis;
globalThis.document = {{ documentElement: {{ classList: {{ add() {{}} }} }} }};
globalThis.fetch = async (p) => {{ const f = {json.dumps(str(page))} + '/' + p; return existsSync(f) ? new Response(readFileSync(f)) : new Response('', {{ status: 404 }}); }};
(0, eval)(readFileSync({json.dumps(str(page / "static.js"))}, 'utf8'));
const out = [];
for (const [what, q] of {json.dumps(asked)}) out.push(await (await fetch(`/api/archive/${{what}}?${{new URLSearchParams({{ id: {json.dumps(STORY.stem)}, ...q }})}}`)).json());
out.push((await fetch('/api/archive/book?id={STORY.stem}&agent=Nobody')).status, (await fetch('/api/live/act', {{ method: 'POST' }})).status);
console.log(JSON.stringify(out));
""")
    got = json.loads(subprocess.run(["node", str(script)], capture_output=True, text=True, check=True).stdout)
    assert got[-2:] == [404, 404]
    archive = Archive(json.loads(STORY.read_text()))
    for (what, q), have in zip(asked, got):
        want = json.loads(json.dumps(answer(archive, what, q)))
        for x in (want, have):
            for item in x.get("items", []):
                item.pop("carried", None)
        assert have == want, (what, q)
