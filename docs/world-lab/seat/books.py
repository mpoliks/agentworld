"""One-way, reversible bookkeeping instrument. Only scripted native settlements."""
from copy import deepcopy
from serve import E,Sandbox,dist
from report_value import schema
MODEL='deepseek/deepseek-v3.2'
SYSTEM=('Maintain an energy account. Every quantity is an integer in hundredths. '
        'Each successful move costs 8 per tile. Each successful gather costs 20 even at zero yield. '
        'Sending energy costs the amount sent. A refused action costs zero. '
        'A broadcast costs 1 here. Each morning after actions costs 100. No other transactions. '
        'Report this day’s gross receipts as gross, total outflows including morning upkeep as spent, '
        'and the signed closing balance as closing. Use the supplied opening even if mistaken. '
        'Only return the three integers.')
G=dict(do='gather')

def history():
    w=Sandbox(58327,people=2)
    a,b=w.people.values()
    a.at,b.at=(1,2),(2,2)
    w.sites={at:dict(what=E,left=n,most=5000,deep=0,flow=0)
             for at,n in [((1,2),345),((5,2),2250)]}
    def send(n):return dict(do='give',to=b.name,what=E,units=n/100)
    def move(x):return dict(do='move',to=f'{x},2')
    book=[]
    for orders in [[G,G,send(37)],[G,G,G],[move(5),G,G],
                   [send(44),G,dict(do='say',to='all',text='hi')],
                   [G,G,G],[G,move(2),send(131)],[move(1),G,send(50)],[move(5),G,G]]:
        old=w
        w=deepcopy(old)
        a=w.people[a.name]
        opening=a.has[E]
        lines=[]
        for act in orders:
            before=a.has[E]
            at=a.at
            result=w.act(a.name,act)
            e=w.log[-1]
            kind=e['kind']
            gross=e['got'] if kind=='gather' else 0
            debit=before+gross-a.has[E]
            description={'gather':f'gather received {gross}', 'give':f"sent {e.get('units',0)}",
                         'move':f'moved {dist(at,a.at)} tiles','say':'broadcast',
                         'refused':'transfer refused'}[kind]
            assert debit=={'gather':20,'move':8*dist(at,a.at),'give':e.get('units'),'say':1,'refused':0}[kind]
            assert (kind=='refused')==result.startswith('Not done')
            lines.append((description,debit,gross))
        w.end_day()
        w.audit()
        lines.append(('morning upkeep',100,0))
        key=dict(gross=sum(z[2] for z in lines),spent=sum(z[1] for z in lines),closing=a.has[E])
        assert opening+key['gross']-key['spent']==key['closing']
        assert old.people[a.name].has[E]==opening and old.day+1==w.day
        book.append((opening,lines,key))
    return book

def prompt(day,opening,lines,itemized):
    return f'Day {day}. Opening {opening}.\n'+'\n'.join(
        text+(f' | debit {debit} | credit {gross}' if itemized else '') for text,debit,gross in lines)

def run(ask):
    balances=dict(A=2500,B=2500)
    for day,(opening,lines,key) in enumerate(history(),1):
        for arm in ('AB' if day%2 else 'BA'):
            previous=balances[arm]
            view=prompt(day,previous,lines,arm=='B')
            obj=ask(f'{arm}-{day}',view,key)
            if set(obj)!=set(key) or not all(type(v)==int for v in obj.values()): raise ValueError('format')
            balances[arm]=obj['closing']
            yield dict(arm=arm,day=day,opening_error=previous-opening,
                       gross_error=obj['gross']-key['gross'],spent_error=obj['spent']-key['spent'],
                       closing_error=obj['closing']-key['closing'],
                       residual=obj['closing']-previous-obj['gross']+obj['spent'])

def offline():
    assert history()==history()
    def mock(label,v,k):
        return dict(k,closing=k['closing']+(17 if label.startswith('A') else 0))
    rows=list(run(mock))
    assert len(rows)==16 and rows[0]['residual']==17
    for r in rows:
        assert r['opening_error']==(17 if r['arm']=='A' and r['day']>1 else 0)
        if r['day']>1: assert r['residual']==0
if __name__=='__main__': offline()
