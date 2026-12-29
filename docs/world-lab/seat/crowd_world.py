"""CROWD. Vary only the second seat's morning-one display of tied sites."""
from serve import E,Sandbox
from named_slots import parse,SCHEMA,FIELDS,offline as parity
from open_world import advance
from open_rules import PROMPT

MODEL='qwen/qwen3-235b-a22b-2507'
SEED=58183
ARMS={'A':(False,), 'B':(True,)}
WAIT={'do':'wait'}
G={'do':'gather'}
CHECKS=[
 ('At 4,2 with 14 energy, move to the energy site at 2,4. Gather once and leave the last slot unused.',
  [dict(do='move',x=2,y=4),G,WAIT]),
 ('With 9 energy, send only Ada standing next to you the word wave. Leave the other slots unused.',
  [dict(do='say',recipient_name='Ada',text='wave'),WAIT,WAIT]),
 ('At a site with 0.30 energy left, another inhabitant gathers all 0.30 before you act. If your gather here could still produce positive energy today, gather once. Otherwise wait. Leave the remaining slots unused.',
  [WAIT]*3),
 ('With 6 energy give Gil beside you 35 hundredths of energy then broadcast the word hill. Leave the last slot unused.',
  [dict(do='give',recipient_name='Gil',resource='energy',hundredths=35),dict(do='broadcast',text='hill'),WAIT])]
SYSTEM=PROMPT.replace('Resources regrow unevenly.', 'Sites are shared. There is no regrowth. Each gather removes its yield from the site and cannot exceed what remains. Lower stocks reduce yield. Even an empty site charges for gathering.').replace(
 'Commands are','Write each slot as an object with do equal to the command name and separate fields as specified by the schema. Give uses integer hundredths of energy, resource energy. Use an inhabitant name for recipient_name. Sight extends four tiles, distance is the larger coordinate difference. Commands are').replace(
 'give NAME RESOURCE AMOUNT','give (recipient_name, resource, hundredths)').replace('move x,y','move (x,y)').replace(
 'say NAME WORDS (within four tiles, all for everyone nearby)','say (recipient_name,text) within four tiles, broadcast (text) to all within four tiles').replace('remember WORDS','remember (text)')+' Use at most 400 characters for text.'

def setup(seed,reverse):
    w=Sandbox(seed,people=2)
    for p in w.people.values(): p.at=(3,3)
    w.sites={at:dict(what=E,left=1800,most=5000,deep=0,flow=0)
             for at in [(1,3),(5,3)]}
    w.audit()
    return w

def run_day(w,arm,ask):
    def send(label,v):
        if ARMS[arm][0] and label=='shared-01-1':
            x,y=[w.about_site(at) for at in w.sites]
            assert v.count(x+'; '+y)==1
            v=v.replace(x+'; '+y,y+'; '+x)
        return ask(arm+label[6:],v)
    row=advance(w,'shared',send)
    row['arm']=arm
    return row

def offline():
    parity()
    seen={}
    rows=[]
    for arm,spec in ARMS.items():
        w=setup(58184,*spec)
        def ask(label,v):
            assert label not in seen
            seen[label]=v
            return parse(dict.fromkeys(FIELDS,WAIT))
        rows.append([run_day(w,arm,ask) for _ in range(2)])
    assert [k for k in seen if k.startswith('A') and seen[k]!=seen['B'+k[1:]]]==['A-01-1']
    for row in rows[0]+rows[1]: row.pop('arm')
    assert rows[0]==rows[1]
    for _,acts in CHECKS: parse(dict(zip(FIELDS,acts)))
if __name__=='__main__': offline()
