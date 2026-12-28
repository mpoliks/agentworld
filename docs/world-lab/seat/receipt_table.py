"""Standalone rendering of six invented timing cases. No request text exported."""
from visibility import exercise, native_day

CASES=[
    ('Sender first',True,3,'give',1,'-FV-'),
    ('Recipient first',False,3,'give',1,'--F-'),
    ('Recipient first',False,2,'give',1,'--.F'),
    ('Sender first',True,1,'give',1,'-..F'),
    ('Nine transfers',True,2,'give',9,'-X.-'),
    ('Nine messages',True,2,'say',9,'-X.-'),
]
LABEL={'-':'Absent','F':'First visible','V':'Still visible','.':'No decision','X':'First dropped'}
COLS=[(1,1),(1,2),(1,3),(2,1)]


def render():
    day=native_day()
    out=['''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>When did the receipt arrive? · World Lab</title>
<style>
*{box-sizing:border-box}body{margin:5vh auto;padding:0 4%;max-width:1120px;background:#102535;color:#edf8f7;font:17px/1.5 system-ui}
small,summary{color:#86e4ce}h1{font:normal clamp(36px,5vw,62px) Georgia;margin:.4em 0}
div{overflow:auto}table{width:100%;border-spacing:4px;min-width:770px;font-size:15px}
th,td{text-align:center;background:#1a3b4e;padding:14px 8px;border-radius:6px}
th:first-child{text-align:left;position:sticky;left:0;background:#163243}
th small{display:block;font-weight:400}thead th{background:none;color:#b9ced9}
.F{background:#86e4ce;color:#102535;font-weight:700}.V{color:#86e4ce}
.X{background:#ffc783;color:#102535}.none{background:#122c3a;color:#a6bbc9}
.event{color:#ffc783;border-left:2px solid #ffc783}
details{margin:18px 0;border-top:1px solid #456478;padding-top:14px}summary{cursor:pointer}
</style><main><small>WORLD LAB　 /　 J15　 ·　 SCRIPTED REPLAY</small>
<h1>When did the receipt arrive?</h1>
<p>Both seats choose before either acts. The transfer happens during the first round. Follow the recipient across each row to find the first decision that includes its receipt.</p>
<div tabindex="0" role="region" aria-label="Scroll to compare the six cases"><table>
<thead><tr><th scope="col">Execution order</th><th>Day 1<br>Look 1</th><th>Action</th><th>Day 1<br>Look 2</th><th>Day 1<br>Look 3</th><th>Day 2<br>Look 1</th></tr></thead><tbody>''']
    for title,first,n,kind,count,expected in CASES:
        seen=exercise(day,first,n,kind,count)
        assert set(seen)==set(COLS[:n]+[(2,1)])
        prior=False
        codes=''
        out.append(f'<tr><th scope="row">{title}<small>Day 1 looks · {n}</small></th>')
        for key in COLS:
            item=seen.get(key)
            if item is None:
                code='.'
            elif item[0]:
                code='V' if prior else 'F'
                prior=True
            elif any(item):
                assert item==(False,)+(True,)*8
                code='X'
            else:
                code='-'
            codes+=code
            info='<br>8 of 9 shown' if code=='X' else ''
            out.append(f'<td class="{"none" if code=="." else code}">{LABEL[code]}{info}</td>')
            if key==(1,1):
                noun='message' if kind=='say' else 'transfer'
                out.append(f'<td class="event">{count} {noun}{"s" if count>1 else ""}</td>')
        assert codes==expected
        out.append('</tr>')
    out.append('''</tbody></table></div>
<p><b>Absent</b> means the decision occurred without the first marker. <b>No decision</b> means the recipient stopped for that day. A visible receipt establishes only that the information was available.</p>
<details><summary>Why does execution order change the next look?</summary>
<p>The runner prepares each seat’s next observation immediately after its actions. When the recipient acts first, the sender’s transfer comes too late for that next observation. If another decision follows later, the receipt can appear there.</p></details>
<details><summary>Which item disappeared?</summary>
<p>In the last two rows the sender acts first. All nine actions succeed. The next look includes only the last eight news items or messages. The oldest marker disappears, even when the transferred energy remains in the inventory.</p></details>
<small>Six invented cases · No human or language model decisions · No live connection</small></main></html>''')
    page='\n'.join(out)
    assert 'fixture_' not in page and '<script' not in page and page.count('<td ')==30
    return page


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('checks required')
    print(render())
