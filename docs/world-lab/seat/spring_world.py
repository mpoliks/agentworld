"""SPRING. One renewable world, inherited use, two new controllers."""
from crowd_world import SYSTEM as BASE, G,WAIT,setup as empty
from named_slots import parse,SCHEMA,offline as parity
from open_world import advance
from report_value import schema
MODEL='deepseek/deepseek-v3.2'
SEED=58291
ARMS={'H':()}
SYSTEM=BASE.replace('There is no regrowth.', 'Sites replenish between days. Growth can vary with season and drought.')
CHECKS=[
 ('At 4,4 with ample energy you move to 6,3 then gather twice on that energy site. Return your final coordinates x and y, and the number of gathers you attempted as attempts.',dict(x=6,y=3,attempts=2)),
 ('A site holds 0.40 energy. Another inhabitant takes 0.40 before your single gather today. You have 10 energy. Return the gross energy you receive in hundredths as gross and your gathering fee in hundredths as fee.',dict(gross=0,fee=20)),
 ('You send a short message to a nearby awake inhabitant on day 11. It is delivered. Return the first day the recipient can read it as day.',dict(day=12)),
 ('At a full site you receive 3.00 energy gross from one gather. You started with 15.00. Return your energy in hundredths immediately after the gather, before upkeep, as balance.',dict(balance=1780))]
def setup(seed):
    w=empty(seed,False)
    for site in w.sites.values(): site['flow']=240
    def initial(label,view): return [dict(do='move',to='1,3'),G,G]
    advance(w,'shared',initial)
    return w

def run_day(w,arm,ask):
    return advance(w,'shared',lambda label,v:ask(arm+label[6:],v))

def offline():
    parity()
    w=setup(58292)
    a,b=w.people.values()
    assert a.at==b.at==(1,3) and w.day==2 and all(w.sites[at]['left']>n for at,n in [((1,3),1050),((5,3),1800)])
    a.at=(4,4)
    w.sites[(6,3)]=dict(what='energy',left=5000,most=5000,flow=0,deep=0)
    w.act(a.name,dict(do='move',to='6,3'))
    assert a.at==(6,3)
    for _ in range(2):
        before=a.has['energy']
        w.act(a.name,G)
        assert a.has['energy']==before+280
    assert a.works==1
    w=setup(58293)
    a,b=w.people.values()
    w.sites[a.at]['left']=40
    w.act(b.name,G)
    assert w.sites[a.at]['left']==0
    before=a.has['energy']
    w.act(a.name,G)
    assert a.has['energy']==before-20
    w.act(a.name,dict(do='say',to=b.name,text='test'))
    w.end_day()
    assert 'test' in w.view(b.name)
    w.audit()
if __name__=='__main__': offline()
