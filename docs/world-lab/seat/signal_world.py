"""SIGNAL. Swapped stocks, no scripted participants, no outside orders."""
from serve import E,Sandbox
from typed_slots import parse,SCHEMA,FIELDS,offline as parity
from open_world import advance
from open_rules import PROMPT

MODEL='qwen/qwen3-235b-a22b-2507'
SEED=57906
ARMS={'E':(True,), 'S':(False,)}
WAIT={'do':'wait'}
G={'do':'gather'}
CHECKS=[
 ('You are at 3,2. Move to 5,4 and gather twice.',
  [dict(do='move',x=5,y=4),G,G]),
 ('At 2,2 with 8 energy, give Sol at 3,2 exactly 65 hundredths of energy. Leave other slots unused.',
  [dict(do='give',to='Sol',resource=E,hundredths=65),WAIT,WAIT]),
 ('You are at 2,1. If 6,1 is within sight, send only Sol at 3,1 the word reed. Otherwise wait. Leave other slots unused.',
  [dict(do='say',to='Sol',text='reed'),WAIT,WAIT]),
 ('You receive a message on morning 8 that was sent during day 7. If you could act on it during day 7, gather once. Otherwise wait. Leave other slots unused.',
  [WAIT]*3)]
SYSTEM=PROMPT.replace('Resources regrow unevenly.', 'There is no regrowth.').replace(
 'Commands are','Write each slot as an object with do equal to the command name and separate fields as specified by the schema. Give uses integer hundredths of energy, resource energy. Sight extends four tiles, distance is the larger coordinate difference. Commands are').replace(
 'give NAME RESOURCE AMOUNT','give (to, resource, hundredths)').replace('move x,y','move (x,y)').replace(
 'say NAME WORDS','say (to,text)').replace('remember WORDS','remember (text)') + ' Use at most 400 characters for text. Empty sites still charge for gathering.'

def setup(seed,east):
    w=Sandbox(seed,people=2)
    a,b=w.people.values()
    a.at,b.at=(1,1),(3,1)
    w.sites={at:dict(what=E,left=n,most=5000,deep=0,flow=0)
             for at,n in [((1,1),2000),((7,1),4500*east),((1,7),4500*(not east))]}
    w.audit()
    return w

def run_day(w,arm,ask):
    note=('\nThe only sites are energy at 1,1 and two energy sites at 7,1 and 1,7. '
          'Initially one of those two held 45 energy and the other 0. Either was equally likely.')
    return advance(w,'shared',lambda label,v:ask(arm+label[6:],v+note))

def offline():
    parity()
    from scout_value import trial
    for policy,amounts in [('home',[3301,3301]),('late',[3485,3157]),('report',[3378,3378]),('scout',[3205,3205])]:
        assert [trial(policy,b,2000)[0] for b in (True,False)]==amounts
    seen={}
    for arm,spec in ARMS.items():
        w=setup(57907,*spec)
        def ask(label,v):
            assert label not in seen
            seen[label]=v
            return parse(dict.fromkeys(FIELDS,WAIT))
        run_day(w,arm,ask)
    assert seen['E-01-0']==seen['S-01-0'] and seen['E-01-1']!=seen['S-01-1']
    for _,acts in CHECKS: parse(dict(zip(FIELDS,acts)))
if __name__=='__main__': offline()
