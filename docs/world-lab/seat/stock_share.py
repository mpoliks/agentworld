"""Non-hosted measurement control. Fixed sites and effort, no adaptive policy."""
from delta_world import setup,run_day,G,WAIT

def control(seed,effort):
    w=setup(seed)
    windows=[]
    for block in range(3):
        gross=[0,0]
        for j in range(6):
            def ask(label,v):
                i=int(label[-1])
                go=[dict(do='move',to=f'{1+4*i},3')] if w.day==1 else []
                return (go+[G]*effort+[WAIT]*3)[:3]
            row=run_day(w,'mock',ask)
            assert row['counts']['asked']==2 and row['counts']['awake_next']==2
            for event in row['events']:
                assert event['kind']!='refused'
                if event['kind']=='gather':
                    i=list(w.people).index(event['by'])
                    assert tuple(event['at'])==(1+4*i,3)
                    gross[i]+=event['got']
        windows.append((gross[0],gross[1],gross[1]/sum(gross)))
    return windows

if __name__=='__main__':
    for effort in (1,2,3):
        windows=control(58967,effort)
        print(effort,windows,100*(windows[-1][-1]-windows[0][-1]))
