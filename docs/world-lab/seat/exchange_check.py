"""J12. Invented messages only. The observer never adds native events."""
from serve import Sandbox, observe, validate, E, dist
from scripts.swarm.native.sandbox import REACH, HEAR

ASK='Would you like one unit?'
YES='Yes please'
NO='No thanks'


def exercise(gap,reply,intent,first=None):
    w=Sandbox(55001,people=2,size=8)
    a,b=w.people.values()
    a.at,b.at=(0,0),(gap,0)
    agents=(a,b)
    heard=seen=sent=delivered=receipt=False
    opening=execution=None
    for day in range(1,5):
        assert w.day==day and all(p.awake for p in agents)
        view={p.name:observe(w,p.name) for p in agents}
        av,bv=view[a.name]['view'],view[b.name]['view']
        assert (ASK in bv)==(day==2 and gap<=HEAR)
        assert not (YES in av and NO in av)
        assert (YES in av or NO in av)==(day==3 and heard and reply is not None)
        assert ('gave you' in bv)==(day==4 and delivered)
        if day==4:
            receipt='gave you' in bv
            break
        plans={a.name:[],b.name:[]}
        if day==1:
            plans[a.name]=[dict(do='say',to=b.name,text=ASK)]
        if day==2:
            heard=ASK in bv
            if heard and reply:
                plans[b.name]=[dict(do='say',to=a.name,text=reply)]
        if day==3:
            seen=YES if YES in av else NO if NO in av else None
            opening=dist(a.at,b.at)<=REACH and a.has[E]>=100
            sent=intent=='always' or (intent=='if_yes' and seen==YES)
            if sent:
                plans[a.name]=[dict(do='give',what=E,units=1,to=b.name)]
            if first:
                plans[b.name]=[dict(do='move',to='5,0')]
        order=list(plans)
        w.rng.shuffle(order)
        if day==3 and first:
            # Explicit counterfactual order after consuming the same shuffle draw.
            order=[a.name,b.name] if first=='sender' else [b.name,a.name]
        for n in order:
            validate(plans[n])
            for act in plans[n]:
                if act['do']!='give':
                    w.act(n,act)
                    continue
                execution=dist(a.at,b.at)<=REACH and a.has[E]>=100
                before=[p.has[E] for p in agents]
                offset=len(w.log)
                w.act(n,act)
                events=w.log[offset:]
                assert len(events)==1
                delivered=events[0]['kind']=='give'
                assert delivered==execution
                if delivered:
                    assert events[0]['by']==a.name and events[0]['to']==b.name
                    assert events[0]['units']==100 and events[0]['what']==E
                else:
                    assert events[0]['kind']=='refused'
                delta=[p.has[E]-v for p,v in zip(agents,before)]
                assert delta==([-100,100] if delivered else [0,0])
        w.end_day()
        w.audit()
    assert sum(e['kind']=='give' for e in w.log)==int(delivered)
    assert receipt==delivered
    return heard,seen,sent,opening,execution,delivered,receipt


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('checks required')
    assert exercise(1,YES,'if_yes')==(True,YES,True,True,True,True,True)
    assert exercise(1,NO,'if_yes')==(True,NO,False,True,None,False,False)
    assert exercise(1,None,'if_yes')==(True,None,False,True,None,False,False)
    assert exercise(1,NO,'always')==(True,NO,True,True,True,True,True)
    assert exercise(1,YES,'never')==(True,YES,False,True,None,False,False)
    assert exercise(3,YES,'if_yes')==(True,YES,True,False,False,False,False)
    assert exercise(1,YES,'if_yes','receiver')==(True,YES,True,True,False,False,False)
    assert exercise(1,YES,'if_yes','sender')==(True,YES,True,True,True,True,True)
    assert exercise(5,YES,'if_yes')==(False,None,False,False,None,False,False)
    print('J12 nine synthetic communication checks passed')
