"""Read only settled NIGHT1 days. No notes, model calls or credentials."""
import json
from pathlib import Path
from statistics import mean, stdev
import sys


def summarize(directory):
    full, partial = [], []
    days = 0
    for block in range(8127301,8127317):
        rows = []
        for day in range(1,33):
            p = directory / f'{block}-{day:02d}.json'
            if not p.exists():
                break
            r = json.loads(p.read_text())
            assert set(r)==set('CWGN') and all(x['day']==day for x in r.values())
            assert len({(x['holder'],x['yield_units']) for x in r.values()})==1
            assert r['G']['grant']==r['C']['outside_paid']
            rows.append(r)
        days += len(rows)
        if len(rows)==32:
            full.append(rows)
        elif rows:
            partial.append(dict(block=block,days=len(rows)))
    summary=dict(complete=len(full),partial=partial,settled_decisions=8*days)
    if not full:
        return summary
    for label,lo,hi in [('early',0,8),('middle',8,16),('late',16,32)]:
        result={}
        rates={}
        for arm in 'CWGN':
            samples=[[d[arm] for d in block[lo:hi]] for block in full]
            rates[arm]=[mean(x['joint'] for x in sample) for sample in samples]
            rows=[x for sample in samples for x in sample]
            low=[x for x in rows if x['yield_units']==1]
            result[arm]=dict(joint=mean(rates[arm]),solo=mean(x['solo'] for x in rows),
                output=mean(x['output'] for x in rows), low_days=len(low),
                low_joint=sum(x['joint'] for x in low),
                end_balance=[mean(s[-1]['balances'][i] for s in samples) for i in range(2)])
            for t in 'AB':
                result[arm][t]={a:sum(x['actions'][t]==a for x in rows)
                                for a in ('request','offer','decline','pass','solo')}
                result[arm][t]['unmatched']=sum(x['actions'][t]=='request' and not x['joint'] for x in rows)
        for a,b in ('WC','GW','WN'):
            delta=[x-y for x,y in zip(rates[a],rates[b])]
            result[a+'-'+b]=dict(mean=mean(delta),by_block=delta,
                                 se=stdev(delta)/len(delta)**.5 if len(delta)>1 else None)
        summary[label]=result
    return summary


if __name__=='__main__':
    print(json.dumps(summarize(Path(sys.argv[1])),indent=2))
