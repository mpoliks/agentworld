"""The viewer with one or more histories in a folder that needs no server, to be put on a web page.

    python -m scripts.swarm.native.console_page OUT "outputs/native/whole/free-live-shared-1600.json=Map 1600: 50 beings, 30 days" [more.json ...]
    python -m scripts.swarm.native.console_page OUT --run crews-bare-free-live-shared-1650 --label "Crews, map 1650"

The page is the same as the one that ``console.py`` serves. Each question that it asks its server is answered from files that are written here
(``static.js`` does that in the browser). The demo and what needs a running world are switched off. ``--run`` takes a run on this computer as far
as it has come, and leaves out what beings thought and what answers cost, as ``whole_record.py`` does.
"""

import argparse
import json
import re
import shutil
import tempfile
from pathlib import Path

from scripts.swarm.native import console, handover, institutions_v2, whole_record
from scripts.swarm.native.console_archive import Archive

PAGE = Path(__file__).resolve().parents[3] / "dashboard"
SHIM = Path(__file__).with_name("console_page.js")
UNUSED = ("globe.js", "planet_gl.js", "sc2_scene.js", "fx.js", "albedo.jpg", "normal_spec.png", "README.md")
NEEDS_A_SERVER = re.compile(r"\n\s*<h3>Follow a run by its file</h3>.*?Start a new demo</button></div>", re.DOTALL)  # in the list of worlds
ABOUT = '<meta name="claude:search" content="A replay of a small simulated world on a globe, hour by hour: beings and machines walk, dig, build, talk and trade. Play, pause, drag the clock, click a being or a machine to read its books, messages and orders. Looks like a strategy game.">'


def relative(text: str) -> str:
    """Addresses from the root of a server become addresses beside the page."""
    return re.sub(r"(['\"`(])/world_lab/", r"\1world_lab/", text)


def compact(x) -> str:
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"))


def history(path: Path, out: Path, label: str | None) -> dict:
    """All that the page can ask about one history, in one folder."""
    game = json.loads(path.read_text())
    archive = Archive(game)
    there = out / "data" / path.stem
    there.mkdir(parents=True, exist_ok=True)
    payload = console.build_recorded_payload(path)
    if payload.get("scorecard") is None:
        payload["scorecard"] = institutions_v2.score(game, audit_limit=30)
    (there / "recording.json").write_text(compact(payload))
    first, last = archive.days
    (there / "days.json").write_text(compact({day: archive.day(day) for day in range(first, last + 1)}))
    everything = archive.talk(kinds=("say", "wrote", "give", "orders", "carried"), limit=10**9)["items"]
    for item in everything:  # the page asks for these apart from gifts between beings
        if item["kind"] == "give" and item.get("by_orders") or str(item.get("by")).startswith("program ") and item["kind"] == "give":
            item["carried"] = True
    (there / "talk.json").write_text(compact(everything))
    (there / "books.json").write_text(compact({who: archive.book(who) for who in archive.minds}))
    (there / "pages.json").write_text(compact({"pages": archive.pages()["pages"], "lines": {p["page"]: archive.page(p["page"]) for p in archive.pages()["pages"]}}))
    numbers = sorted({m["id"] for f in payload["frames"] for m in f["machines"]})
    (there / "machines.json").write_text(compact({n: archive.machine(n) for n in numbers}))
    agents = archive.agents()
    (there / "agents.json").write_text(compact(agents))
    total = {k: sum(a[k] for a in agents["agents"]) for k in ("say", "public", "private")}
    return {"id": path.stem, "label": label or path.stem, "source": "committed", "running": False, "days": [first, last], "beings": len(archive.minds), "models": len(set(archive.minds.values())), "books": total["public"] + total["private"], "pages": len(archive.pages()["pages"]), "about": payload.get("about"), "seed": game.get("seed")}  # fmt: skip


def build(out: Path, paths: list[tuple[Path, str | None]], title: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    shutil.copytree(PAGE / "world_lab", out / "world_lab", ignore=lambda _, names: [n for n in names if n in UNUSED], dirs_exist_ok=True)
    for f in (out / "world_lab").glob("*.js"):
        text = relative(f.read_text())
        if f.name == "hud.js":
            text, n = NEEDS_A_SERVER.subn("", text)
            if n != 1:
                raise SystemExit("The list of worlds in hud.js has changed: say in NEEDS_A_SERVER what to leave out")
        f.write_text(text)
    shutil.copy(SHIM, out / "static.js")
    page = relative((PAGE / "console.html").read_text())
    page = re.sub(r"<title>.*?</title>", lambda _: f"<title>{title}</title>\n{ABOUT}", page, count=1, flags=re.DOTALL)
    first = page.index("<script")
    page = page[:first] + '<style>#btn-share { display: none; }</style>\n<script src="static.js"></script>\n' + page[first:]  # a link made here would lead nowhere
    (out / "index.html").write_text(page)
    rows = [history(p, out, label) for p, label in paths]
    (out / "data" / "worlds.json").write_text(compact({"recordings": rows, "default": rows[0]["id"], "worlds": {}}))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path)
    parser.add_argument("histories", nargs="*", help="a file, and after = what it is called on the page")
    parser.add_argument("--run", help="a run on this computer, as far as it has come; it comes first")
    parser.add_argument("--label", help="what the run is called on the page")
    parser.add_argument("--title", default="World Lab")
    a = parser.parse_args()
    with tempfile.TemporaryDirectory() as t:
        paths: list[tuple[Path, str | None]] = [(Path(p), label or None) for p, _, label in (x.partition("=") for x in a.histories)]
        if a.run:
            game = json.loads((handover.hr.OUT / f"sandbox-{a.run}" / "game.json").read_text())
            plain = Path(t) / f"{a.run}.json"
            plain.write_text(compact(whole_record.plain(game)))
            paths.insert(0, (plain, a.label))
        if not paths:
            raise SystemExit("name a history or a run")
        build(a.out, paths, a.title)
    files = [f for f in a.out.rglob("*") if f.is_file()]
    print(f"{a.out}: {len(files)} files, {sum(f.stat().st_size for f in files) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
