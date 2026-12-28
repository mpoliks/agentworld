"""Read-only S6 accounting. Only aggregate outputs. Unit of analysis = map."""
import csv
import json
from pathlib import Path
from statistics import mean, median
import sys


def account(folder):
    with Path(__file__).with_name('S6.csv').open() as f:
        published = {(int(r['seed']),r['arm']):r for r in csv.DictReader(f)}
    for seed in range(55602,55610):
        def read(arm, d):
            row = json.loads((folder/f'{seed}-{arm}-{d}.day').read_text())
            assert row['day']==d and row['awake'] and 'give' not in row['counts']
            assert type(row['energy']) is type(row['gathered']) is int
            assert row['hosted']==(arm=='switch' and 5<=d<=12)
            return row
        opening = read('shared',4)['energy']
        def arm_values(arm):
            rows = [read(arm,d) for d in range(5,17)]
            g = sum(r['gathered'] for r in rows[:8])
            h = sum(r['gathered'] for r in rows[8:])
            end = rows[-1]['energy']
            baseline = published[seed,arm]
            assert g == round(100*float(baseline['energy']))
            assert end == round(100*float(baseline['end']))
            n = rows[7]['energy']-opening
            m = end-rows[7]['energy']
            return [(r['weather'],r['order']) for r in rows], (g,n,g-n,h,m,h-m,end)
        x,a = arm_values('continue')
        y,b = arm_values('switch')
        assert x==y
        delta = [v-u for u,v in zip(a,b)]
        assert delta[1]+delta[4]==delta[6]
        yield delta + [delta[0]+delta[3],delta[2]+delta[5]]


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('checks required')
    rows = list(account(Path(sys.argv[1])))
    for label,vec in zip('earlyG earlyN earlyR lateG lateN lateR final totalG totalR'.split(),zip(*rows)):
        loo = [(sum(vec)-v)/700 for v in vec]
        print(label, f'{mean(vec)/100:+.5f}', f'{median(vec)/100:+.3f}',
              sum(v>0 for v in vec), sum(v==0 for v in vec), sum(v<0 for v in vec),
              f'{min(loo):+.3f}', f'{max(loo):+.3f}')
