"""Generate J6.html from the fixed J4 synthetic fixture only."""
from copy import deepcopy
from html.parser import HTMLParser
from forks import Rehearsal, state, fork, check_shocks

DIRECT = 'direct-fixture'


def snapshot(book):
    before, after = book.game.frames[-2:]
    event = book.history[-1]
    actions = [a['do'] for a in event['acts']]
    assert set(actions) <= {'move','remember','gather'}
    assert event['day'] == before['day'] == after['day']-1
    return (event['source'], ' · '.join(actions) or 'wait',
            before['energy'], after['energy'], tuple(after['at']))


def fixture():
    root = Rehearsal(None)
    root.advance(1,DIRECT,[dict(do='remember',text='synthetic')])
    days = [[snapshot(root)]*3]
    root.advance(2,'collector')
    days.append([snapshot(root)]*3)
    saved = state(root)
    a,b,c = branches = [fork(root) for _ in range(3)]
    a.advance(3,DIRECT,[])
    b.advance(3,'collector')
    c.advance(3,DIRECT,deepcopy(b.history[-1]['acts']))
    for day in (3,4):
        if day==4:
            for book in branches:
                book.advance(4,DIRECT,[])
        check_shocks(*branches)
        assert state(b)==state(c) and state(root)==saved
        days.append([snapshot(book) for book in branches])
    assert days[2][1][0]!=days[2][2][0]
    for book in [root,*branches]:
        book.db.close()
    return days


def render():
    days = fixture()
    titles = ['Direct wait','Delegated','Matched actions']
    phases = ['Memory','Collection','Handoff','Return']
    text = ['A direct script writes a note. All three columns show the same history.',
            'The collector takes one turn. The economy splits after this day.',
            'A waits. B delegates to the collector. C submits the same actions directly.',
            'All three scripts wait. No controller can undo the effects of earlier actions.']
    out = ['''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>One seat, three histories · Agentworld</title>
<style>
*{box-sizing:border-box}body{margin:auto;padding:5vw 4vw;max-width:1120px;background:#102535;color:#eff8f5;font:17px/1.5 system-ui}
small,footer,dt{color:#afc7d4}small{letter-spacing:.13em}h1{font:normal clamp(38px,6vw,72px)/1.1 Georgia;margin:.4em 0}
fieldset{border:0;padding:0;margin:2em 0 0;min-width:0}legend{padding-bottom:.6em}
input{position:absolute;opacity:0;width:1px}
label{display:inline-block;width:25%;padding:.8em .4em;text-align:center;cursor:pointer;background:#203e51;border-bottom:3px solid #587482}
input:checked+label{color:#102535;background:#86e4ce;border-color:#86e4ce}
input:focus-visible+label{outline:3px solid #ffc783;outline-offset:-4px}
section{display:none}#d1:checked~#p1,#d2:checked~#p2,#d3:checked~#p3,#d4:checked~#p4{display:block}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
article{border:1px solid #456478;border-radius:12px;padding:1em;background:#173143}
h2{font-size:1.13em;margin:0}b{color:#86e4ce}strong{color:#ffc783}dd{margin:0;font-variant-numeric:tabular-nums}dt{font-size:.85em;margin-top:.85em}
footer{border-top:1px solid #456478;padding-top:1em;font-size:.86em}
@media(max-width:740px){.grid{grid-template-columns:1fr}label{font-size:13px}dl{display:grid;grid-template-columns:35% 65%;margin-bottom:0}dt{margin:0}}
</style><body><small>AGENTWORLD　/　J6　 ·　 READ ONLY</small>
<h1>One seat, three histories</h1>
<p>Scripted simulations — no LLM decisions. One synthetic map, eight seats, no participants.</p>
<fieldset><legend>Choose a day to compare all three branches</legend>''']
    for d,phase in enumerate(phases,1):
        checked = ' checked' if d==3 else ''
        out.append(f'<input type="radio" name="day" id="d{d}"{checked}><label for="d{d}">{d} · {phase}</label>')
    for d,rows in enumerate(days,1):
        out.append(f'<section id="p{d}"><p>{text[d-1]}</p><div class="grid">')
        for i,(source,actions,start,end,pos) in enumerate(rows):
            role = '<strong>Collector script</strong>' if source=='collector' else '<b>Direct script</b>'
            title = titles[i] if d>=3 else 'Shared history'
            out.append(f'''<article><h2>{'ABC'[i]} · {title}</h2>{role}
<dl><dt>Plan</dt><dd>{actions}</dd><dt>Energy</dt><dd>{start:.2f} → {end:.2f}</dd>
<dt>Net change</dt><dd>{end-start:+.2f}</dd><dt>Final tile</dt><dd>{pos[0]}, {pos[1]}</dd></dl></article>''')
        out.append('</div>')
        if d>=3:
            out.append(f'<p><b>B and C match</b> across the complete simulated state. B holds {rows[1][3]-rows[0][3]:+.2f} energy relative to A.</p>')
        out.append('</section>')
    out.append('''</fieldset><footer>Sandbox · map 55001 · Seven neighbors collect throughout. The closing balance includes overnight costs. Matching actions checks the handoff software. This example cannot tell us whether delegation generally pays.</footer></body></html>''')
    return ''.join(out)


class Check(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
    def handle_starttag(self,tag,attrs):
        assert tag not in ('script','form','iframe','img','link')
        assert not {'src','href','action'} & dict(attrs).keys()
        self.tags.append((tag,dict(attrs)))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('checks required')
    page = render()
    assert page==render()
    check = Check()
    check.feed(page)
    for tag,key,prefix in [('input','id','d'),('label','for','d'),('section','id','p')]:
        assert [a[key] for t,a in check.tags if t==tag]==[prefix+str(i) for i in range(1,5)]
    assert sum(t=='article' for t,a in check.tags)==12
    assert [a['id'] for t,a in check.tags if 'checked' in a]==['d3']
    print(page)
