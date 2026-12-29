"""J18. Only disposable copies of synthetic session states enter the projection."""
from copy import deepcopy
from dataclasses import dataclass
from serve import E


@dataclass(frozen=True)
class Balance:
    day: int
    neighbor: int
    held: int
    gathered: int
    spent: int


def holdings(w):
    return sum(p.has[E] for p in w.people.values())


def matched(a,b):
    if (tuple(a.views)!=tuple(b.views) or len(a.views)!=8 or a.name!=b.name
            or a.w.rng.getstate()!=b.w.rng.getstate() or a.w.trouble!=b.w.trouble
            or a.w.day!=b.w.day):
        raise ValueError('unmatched conditions')


def project(selected,control,neighbor):
    a,b=deepcopy(selected),deepcopy(control)
    matched(a,b)
    histories=[]
    for day in range(a.w.day,a.w.day+3):
        rows=[]
        for game in (a,b):
            w=game.w
            before,used,offset=holdings(w),w.used[E],len(w.log)
            game.advance(day,[])
            w.audit()
            gathered=sum(e['got'] for e in w.log[offset:]
                         if e['kind']=='gather' and e['what']==E)
            spent=w.used[E]-used
            if holdings(w)-before!=gathered-spent:
                raise ValueError('unreconciled day')
            rows.append(Balance(day,w.people[neighbor].has[E],holdings(w),gathered,spent))
        matched(a,b)
        histories.append(tuple(rows))
    return tuple(histories)


def panel(history):
    if history is None:
        return '<p>Projection unavailable. The settled day is unchanged.</p>'
    out=[f'''<h2>Days {history[0][0].day}–{history[-1][0].day} · Scripted projection</h2>
<p>The settled day stays saved in memory. In both copies the first seat waits and all seven neighbors collect.
Neighbor tracks the seat that used the mock in the selected branch. Group holdings include that seat.
Harvest and spending cover one day each.</p>''']
    for i,title in enumerate(('Selected','Control')):
        out.append(f'<details open><summary>{title} · closing energy</summary><div style="overflow:auto"><table>'
                   '<tr><th>Day</th><th>Neighbor</th><th>Group</th><th>Harvest</th><th>Spent</th></tr>')
        for pair in history:
            row=pair[i]
            out.append(f'<tr><td>{row.day}</td><td>{row.neighbor/100:.2f}</td>'
                       f'<td>{row.held/100:.2f}</td><td>{row.gathered/100:.2f}</td>'
                       f'<td>{row.spent/100:.2f}</td></tr>')
        out.append('</table></div></details>')
    return ''.join(out)
