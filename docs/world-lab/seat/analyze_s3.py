"""Read completed private S3 traces and emit public counts only."""
import csv
import json
from pathlib import Path
import sys
from collections import Counter

def summarize(root):
    assert (root/'complete').exists() and not (root/'halt').exists()
    for seed in range(55302,55310):
        arms=[]
        for n in (1,2):
            days=[json.loads((root/f'{seed}-{n}-{i}.day').read_text()) for i in range(1,33)]
            assert [d['day'] for d in days]==list(range(1,33))
            arms.append(days)
        mismatch=next((x['day'] for x,y in zip(*arms) if x['weather']!=y['weather']),None)
        people=arms[1][0]['awake']
        assert len(people)==8 and arms[0][0]['awake']==people
        for n,days in enumerate(arms,1):
            for i,name in enumerate(people):
                events=[e for d in days for e in d['events'] if e.get('by')==name]
                kinds=Counter(e['kind'] for e in events)
                output=Counter()
                for e in events:
                    if e['kind']=='gather':
                        output[e['what']]+=e['got']
                yield [seed,n,i+1,'model' if i<n else 'script',mismatch,
                       sum(name in d['awake'] for d in days),
                       *(kinds[k] for k in ('move','remember','say','give','refused','gather')),
                       *(output[k]/100 for k in ('energy','stone','clay','fibre','metal','salt'))]


if __name__=='__main__':
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow('seed models seat controller first_weather_difference awake move remember say give refused gather energy stone clay fibre metal salt'.split())
    writer.writerows(summarize(Path(sys.argv[1])))
