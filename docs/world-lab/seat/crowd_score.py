"""Public aggregate computation over private records. Nothing here opens a session."""
def score(rows):
    names=list(rows[0]['before'])
    scores=[]
    for n in names:
        shadow={(1,3):1800,(5,3):1800}
        seq=[]
        gross=empty=refused=travel=speech=gifts=0
        for row in rows:
            daily=[]
            for e in row['events']:
                if e.get('by')!=n: continue
                if e['kind']=='gather':
                    at=tuple(e['at'])
                    stock=shadow[at]
                    shadow[at]-=min(stock,round(300*(.25+.75*min(1,stock/3000))))
                    gross+=e['got']
                    if e['got']: daily.append('L' if at==(1,3) else 'R')
                    else: empty+=1
                refused+=e['kind']=='refused'
                gifts+=e['kind']=='give'
                speech+=e['kind']=='say'
            for act,r in zip(row['actions'][n],row['results'][n],strict=True):
                if act['do']=='move': travel-=r['energy_delta']
            seq.append(''.join(daily))
        path=''.join(seq)
        scores.append(dict(harvests=seq,gross=gross,empty=empty,refused=refused,
                switches=sum(a!=b for a,b in zip(path,path[1:])),moves_cost=travel,
                speech=speech,gifts=gifts,end=rows[-1]['after'][n]['energy'],
                interference=3600-sum(shadow.values())-gross))
    return scores

def offline():
    from crowd_world import setup,run_day
    for same in (True,False):
        w=setup(58186,False)
        def orders(label,v):
            first=[dict(do='move',to='1,3' if same or label.endswith('0') else '5,3')] if w.day==1 else []
            return first+[dict(do='gather')]*(3-len(first))
        result=score([run_day(w,'A',orders) for _ in range(4)])
        assert sum(r['gross'] for r in result)==(1800 if same else 3224)
        assert sum(r['interference'] for r in result)==(1424 if same else 0)
        assert all(r['moves_cost']==16 and r['switches']==0 for r in result)
if __name__=='__main__': offline()
