"""Render from repository root with markdown-it-py 4.4.0. No external assets."""

import csv
import re
import sys
from pathlib import Path

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[3]
DOC = ROOT / "docs/research"
BASE = "https://github.com/mpoliks/agentworld/"
MD = MarkdownIt().enable("table")


def rows(name):
    with (ROOT / "outputs/astra" / name).open() as f:
        return list(csv.DictReader(f))


def meter(label, percent):
    return f'<div class="meter">{label} <b>{percent:.2f}%</b><div><i style="width:{percent}%"></i></div></div>'


def comparison():
    data = [
        r
        for r in rows("cycle5c/blocks.csv")
        if r["deadline"] == "12"
        and r["metric"] == "maximum"
        and r["history"] == "base"
        and int(r["capacity"]) <= 4
    ]
    assert [r["capacity"] for r in data] == list("1234")
    parts = ["<fieldset><legend>Slots per supplier</legend>"]
    for i, r in enumerate(data, 1):
        assert r["n"] == "320"
        parts.append(
            f'<input type="radio" name="slots" id="s{i}" {"checked" if i == 2 else ""}><label for="s{i}">{i}</label>'
        )
    for i, r in enumerate(data, 1):
        diff = 100 * float(r["difference"])
        assert abs(diff - 100 * (float(r["rotate"]) - float(r["fixed"]))) < 0.001
        parts.append(
            f'<div class="panel p{i}" aria-live="polite"><strong>Rotation {diff:+.2f} percentage points</strong>'
            + meter("Fixed", 100 * float(r["fixed"]))
            + meter("Rotation", 100 * float(r["rotate"]))
            + "</div>"
        )
    return (
        "".join(parts)
        + "<small>Recorded maximum coverage · 320 histories · 12-turn deadline. Select a capacity to inspect a different recorded condition.</small></fieldset>"
    )


def incidence():
    data = rows("cycle8/audit.csv")
    assert len({r["seed"] for r in data}) == len(data) == 144
    assert all(float(r["active"]) == 1 and float(r["meanNet"]) == 9 for r in data)
    totals = [sum(int(r[key]) for r in data) for key in ("realHurt", "imaginedHurt")]
    assert totals == [37, 614]
    return (
        "<aside><strong>People worse off despite continuous coverage</strong>"
        + "".join(
            meter(label, 100 * n / 1152)
            for label, n in zip(["Actual mobility", "Imagined mobility"], totals, strict=True)
        )
        + "<small>Recorded counts · 1,152 participants in congested economies only</small></aside>"
    )


def link(match):
    url = match[1]
    if url.startswith("https://"):
        return match[0]
    file = (DOC / url).resolve()
    assert file.exists(), file
    if file.name in pages:
        target = "#" + file.stem
    else:
        target = (
            BASE
            + ("tree/" if file.is_dir() else "blob/")
            + "bc7e0a1/"
            + file.relative_to(ROOT).as_posix()
        )
    return f'href="{target}"'


pages = ["dossier.md", "model_boundary.md", "eight_promises.md"]
style = """
*{box-sizing:border-box}body{margin:0;background:#f6f3eb;color:#172e2c;font:18px/1.6 system-ui,sans-serif}
main,nav{max-width:870px;margin:auto;padding:0 24px}header{background:#123a38;color:white;padding:18px 0}
nav{display:flex;flex-wrap:wrap;gap:12px 24px;font-size:15px}nav a{color:white}
h1,h2{font-family:Georgia,serif;font-weight:400;line-height:1.12;text-wrap:balance}
h1{font-size:clamp(44px,7vw,74px);margin:.35em 0}h2{font-size:clamp(30px,5vw,43px);margin-top:1.6em}
article{padding:32px 0 60px;border-bottom:5px solid #123a38}article>p:first-child strong,small{font-size:14px;letter-spacing:.02em}
a{color:#086458;text-underline-offset:3px}table{border-collapse:collapse;font-size:15px;line-height:1.4;width:100%}
th,td{text-align:left;padding:10px 6px;border-bottom:1px solid #b1bdb5;vertical-align:top}th{background:#e2e8de}
.scroll{overflow:auto}fieldset,aside{min-width:0;margin:30px 0;background:#123a38;color:white;border:0;border-radius:12px;padding:24px}
legend{float:left;width:100%;margin-bottom:10px}label{cursor:pointer;display:inline-block;padding:6px 15px;border:1px solid white;margin-right:6px;border-radius:5px}
input{position:absolute;opacity:0}input:checked+label{color:#123a38;background:#dafa99}input:focus-visible+label{outline:3px solid orange}
.panel{display:none;margin-top:18px}#s1:checked~.p1,#s2:checked~.p2,#s3:checked~.p3,#s4:checked~.p4{display:block}
.meter{margin:12px 0}.meter b{float:right}.meter div{background:#42605c;height:14px}.meter i{height:100%;display:block;background:#dafa99}.meter+.meter i{background:#ffab83}
@media print{body{font-size:11pt;background:white}nav,fieldset,aside{display:none}article+article{break-before:page}tr,h2{break-inside:avoid}h2{break-after:avoid}.scroll{overflow:visible}table{font-size:9pt}}
"""
html = (
    '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Eight Promises · Agentworld 01</title><style>'
    + style
    + '</style><header><nav>AGENTWORLD / 01 <a href="#dossier">Cycles 1–8</a><a href="#model_boundary">Model decisions</a><a href="#eight_promises">Installation</a></nav></header><main>'
)
for page in pages:
    body = MD.render((DOC / page).read_text())
    body = re.sub('href="([^"]+)"', link, body)
    body = body.replace("<table>", '<div class="scroll"><table>').replace(
        "</table>", "</table></div>"
    )
    if page == "dossier.md":
        for marker, graph in [
            ("<p>At two slots,", comparison()),
            ("<p>Across <strong>all", incidence()),
        ]:
            assert body.count(marker) == 1
            body = body.replace(marker, graph + marker)
    html += f'<article id="{Path(page).stem}">{body}</article>'
Path(sys.argv[1]).write_text(html + "</main></html>\n")
