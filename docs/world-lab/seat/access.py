"""Offline diagnostic of completed S6 pairs. No API adapter or live world inputs."""
import json
from pathlib import Path
from statistics import mean, median
import sys
from unittest.mock import patch
import paired
from envelope import verify, MODEL
from slots import parse
from serve import E, Sandbox

SEEDS = range(55602,55610)


def inspect(folder, seed):
    trace = {}
    seen = set()

    class Observed(Sandbox):
        def end_day(self):
            d = self.day
            me = next(iter(self.people))
            events = [e for e in self.log[getattr(self,'offset',0):]
                      if e['kind']=='gather' and e['what']==E]
            if d>=5:
                own = [e for e in events if e['by']==me]
                point = own[0]['at'] if own else None
                earlier = [] if not own else [e for e in events[:events.index(own[0])] if e['at']==point]
                self.snapshot = (self.stock, self.position, point,
                                 len({e['by'] for e in earlier}),sum(e['got'] for e in earlier),
                                 sum(e['got'] for e in own),sum(e['got'] for e in events),len(own))
            super().end_day()
            self.stock = {k:v['left'] for k,v in self.sites.items() if v['what']==E}
            self.position = self.people[me].at
            self.offset = len(self.log)
            if d>=5:
                trace['current'] = self.snapshot

    def read(label,suffix):
        return json.loads((folder/(label+'.'+suffix)).read_text())

    def ask(label,view):
        req = read(label,'request')
        verify(req)
        assert req['messages'][-1]==dict(role='user',content=view)
        r = read(label,'reply')
        assert r['model']==MODEL and r['provider'].lower()=='parasail'
        choice = r['choices'][0]
        assert choice['finish_reason']=='stop' and label not in seen
        seen.add(label)
        return parse(choice['message']['content'])

    def record(label,row):
        assert read(label,'day')==json.loads(json.dumps(row))
        _,arm,day = label.split('-')
        if int(day)>=5:
            trace[arm,int(day)] = item = trace.pop('current')
            assert item[5]==row['gathered']

    with patch.object(paired,'Sandbox',Observed):
        paired.pair(seed,ask,record)
    assert len(seen)==8 and len(trace)==24
    a,b = [[trace[arm,d] for d in range(5,17)] for arm in ('continue','switch')]
    assert a[0][:2]==b[0][:2]
    start = a[0][1]
    x,y = a[8],b[8]
    out = dict(surface=sum(y[0].values())-sum(x[0].values()),
               start=y[0][start]-x[0][start], moved=int(x[1]!=y[1]))
    for label,i in [('all',0),('late',8)]:
        for actor,k in [('own',5),('total',6)]:
            out[label+actor]=sum(v[k]-u[k] for u,v in zip(a[i:],b[i:]))
        out[label+'others']=out[label+'total']-out[label+'own']
    for u,v in zip(a[8:],b[8:]):
        A,B = u[0],v[0]
        p,q = u[2],v[2]
        def add(key,value):
            out[key]=out.get(key,0)+value
        add('missing',int(p is None or q is None))
        add('noA',int(p is None))
        add('noB',int(q is None))
        if p is None or q is None:
            continue
        add('atStartA',int(p==start))
        add('atStartB',int(q==start))
        assert B[q]-A[p]==B[p]-A[p]+B[q]-B[p]==B[q]-A[q]+A[q]-A[p]
        add('different',int(p!=q))
        add('open',B[q]-A[p])
        add('available',B[q]-v[4]-A[p]+u[4])
        add('stockA',B[p]-A[p])
        add('stockB',B[q]-A[q])
        add('placeB',B[q]-B[p])
        add('placeA',A[q]-A[p])
        add('aheadA',u[3])
        add('aheadB',v[3])
        add('diffAhead',int(u[3]!=v[3]))
        add('diffCount',int(u[7]!=v[7]))
        add('equalYetGain',int(p==q and A[p]==B[q] and u[3:5]==v[3:5] and u[5]!=v[5]))
    return out


if __name__=='__main__':
    folder = Path(sys.argv[1])
    if not __debug__ or not (folder/'complete').is_file() or (folder/'halt').exists():
        raise RuntimeError('requires checked, completed archive')
    if any(not p.with_suffix('.reply').is_file() for p in folder.glob('*.request')):
        raise RuntimeError('missing decision')
    rows = [inspect(folder,seed) for seed in SEEDS]
    for k in rows[0]:
        v = [r[k] for r in rows]
        print(k, 'sum',sum(v),'mean',mean(v),'median',median(v),'+/0/-',
              sum(x>0 for x in v),v.count(0),sum(x<0 for x in v))
    for k in ['atStartA','atStartB','surface','start','moved','different','lateown','lateothers','alltotal','stockA','stockB','placeB','placeA']:
        print(k,[r[k] for r in rows])
