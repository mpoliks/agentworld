"""S5 paired takeover. Requires a private, request-once hosted adapter."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from serve import E, Sandbox, observe, collect, validate
from slots import fixtures, SPEC, action


def once(folder, label, request, send):
    pending = folder / (label+'.request')
    saved = folder / (label+'.reply')
    if saved.exists():
        if json.loads(pending.read_text()) != request:
            raise RuntimeError('request changed')
        return json.loads(saved.read_text())
    if pending.exists():
        raise RuntimeError('unresolved decision')
    with pending.open('x') as f:
        json.dump(request, f)
    response = send(request)
    temp = folder / (label+'.partial')
    with temp.open('x') as f:
        json.dump(response, f)
    temp.replace(saved)
    return response


def pair(seed, ask, record):
    base = Sandbox(seed,people=8)
    name = next(iter(base.people))
    def day(w, arm):
        d = w.day
        actors = {p.name:observe(w,p.name) for p in w.awake()}
        orders = {}
        hosted = arm=='switch' and 5<=d<=12 and name in actors
        for n,v in actors.items():
            acts = ask(f'{seed}-{arm}-{d}',v['view']) if hosted and n==name else collect(v)
            validate(acts)
            orders[n] = acts
        start=len(w.log)
        order=list(orders)
        w.rng.shuffle(order)
        for n in order:
            for a in orders[n]:
                if a['do']!='wait':
                    w.act(n,a)
        w.end_day()
        w.audit()
        events=[e for e in w.log[start:] if e.get('by')==name]
        row=dict(day=d, awake=name in actors, hosted=hosted, order=order,
                 waited=hosted and all(a['do']=='wait' for a in orders[name]),
                 energy=w.people[name].has[E], weather=w.trouble,
                 gathered=sum(e['got'] for e in events if e['kind']=='gather' and e['what']==E),
                 counts=[e['kind'] for e in events])
        record(f'{seed}-{arm}-{d}',row)
        return row

    prefix=[day(base,'shared') for _ in range(4)]
    site=base.sites.get(base.people[name].at,{}).get('what','none')
    a,b=deepcopy(base),deepcopy(base)
    assert a.rng.getstate()==b.rng.getstate()
    assert observe(deepcopy(a),name)==observe(deepcopy(b),name)
    histories=[]
    rows=[]
    for arm,w in [('continue',a),('switch',b)]:
        days=prefix+[day(w,arm) for _ in range(12)]
        histories.append(days)
        window=days[4:12]
        rows.append(dict(seed=seed,arm=arm,site=site,
                         energy=sum(x['gathered'] for x in window)/100,
                         gathers=sum(x['counts'].count('gather') for x in window),
                         waits=sum(x['waited'] for x in window),
                         transfers=sum(x['counts'].count('give') for x in window),
                         awake=sum(x['awake'] for x in days),end=days[-1]['energy']/100,
                         calls=sum(x['hosted'] for x in window)))
    divergence = next((x['day'] for x,y in zip(*histories) if x['weather']!=y['weather']),None)
    for row in rows:
        row['weather_difference']=divergence
    return rows


if __name__=='__main__':
    fixtures()
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        def fail(_):
            raise TimeoutError
        try:
            once(folder,'unanswered',{},fail)
        except TimeoutError:
            pass
        try:
            once(folder,'unanswered',{},lambda _: None)
        except RuntimeError:
            pass
        else:
            raise AssertionError
        assert once(folder,'ready',{},lambda _:42)==once(folder,'ready',{},fail)
        records={}
        def log(k,v):
            if k in records:
                assert records[k]==v
            records[k]=v
        def ask(k,v):
            return once(folder,k,dict(view=v),lambda _: [action('wait')]*3)
        r=pair(55500,ask,log)
        assert r==pair(55500,ask,log)
        assert len(records)==28
        print('S5 fixture and interruption checks passed')
