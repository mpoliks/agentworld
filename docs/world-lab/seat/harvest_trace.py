"""J22. Synthetic settlement observer. Never writes to a session."""
from copy import deepcopy
from html import escape
from types import SimpleNamespace
from forks import state, check_opening
from serve import E, collect


def require(ok):
    if not ok:
        raise ValueError('unmatched harvest reconstruction')


def reconstruct(opening, day, direct):
    require(day.status=='settled')
    g=deepcopy(opening)
    w=g.w
    plans={n:collect(o) for n,o in g.views.items()}
    plans[g.name]=deepcopy(direct)
    plans[day.seat]=deepcopy(day.mock_orders)
    order=list(plans)
    check_opening(g,day.opening_state,order)
    w.rng.shuffle(order)
    require(tuple(order)==day.execution_order)
    rows=[]
    feedback=[]
    totals={}
    for n in order:
        p=w.people[n]
        start=p.has[E]
        gross=cost=0
        for a in plans[n]:
            made,used=w.made[E],w.used[E]
            site=w.sites.get(p.at)
            before=site['left'] if site else None
            result='Waited.' if a['do']=='wait' else w.act(n,a)
            gain,charge=w.made[E]-made,w.used[E]-used
            gross+=gain
            cost+=charge
            if a['do']=='gather' and site and site['what']==E:
                require(before-site['left']==gain)
                rows.append((n,p.at,before,gain,site['left'],charge))
            if n==g.name:
                feedback.append(a['do']+' · '+result)
        require(start+gross-cost==p.has[E])
        totals[n]=(start,gross,cost,p.has[E])
    used=w.used[E]
    w.end_day()
    g.open_day(feedback)
    w.audit()
    require(state(SimpleNamespace(game=g))==state(day))
    night={n:t[3]-w.people[n].has[E] for n,t in totals.items()}
    require(sum(night.values())==w.used[E]-used)
    at=w.people[g.name].at
    return (totals[g.name],night[g.name],at,[r for r in rows if r[1]==at])


def panel(trace):
    if trace is None:
        return '<p>Observer reconstruction unavailable.</p>'
    (start,gross,cost,subtotal),night,at,rows=trace
    body=[f'<details><summary>Observer replay · gathering at {at}</summary>',
          '<p>Reconstructed after settlement. These details were unavailable at decision time.</p>',
          f'<p>Your energy · {start/100:.2f} opening + {gross/100:.2f} gathered − '
          f'{cost/100:.2f} actions − {night/100:.2f} overnight = {(subtotal-night)/100:.2f} closing.</p>']
    if rows:
        body.append('<div style="overflow:auto"><table><tr><th>Seat in order</th><th>Before</th>'
                    '<th>Taken</th><th>Left</th><th>Gather cost</th></tr>')
        for n,_,before,gain,left,fee in rows:
            body.append(f'<tr><td>{escape(n)}</td><td>{before/100:.2f}</td><td>{gain/100:.2f}</td>'
                        f'<td>{left/100:.2f}</td><td>{fee/100:.2f}</td></tr>')
        body.append('</table></div>')
    else:
        body.append('<p>No energy gathering at the reached location.</p>')
    return ''.join(body)+'</details>'
