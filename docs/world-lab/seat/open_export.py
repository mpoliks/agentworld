"""Aggregate completed OPEN1 blocks. Never export messages, memory or model replies."""
import json
from pathlib import Path
from open_counts import summarize


def export(source, stop):
    if not (source/f'finished-{stop}').exists():
        raise ValueError('incomplete block')
    rows = [json.loads(p.read_text()) for p in sorted(source.glob('*.row'))
            if int(p.stem.split('-')[1]) <= stop]
    report = summarize(rows)
    assert len(rows) == min(stop, 6) + 2*max(0, stop-6)
    days = []
    code = {n:str(i+1) for i,n in enumerate(sorted(rows[0]['before']))}
    for r in sorted(rows,key=lambda x:(x['day'],x['arm'])):
        events = r['events']
        gives = [[code[e['by']], code.get(e['to'],'ground'), e['what'], e['units']]
                 for e in events if e['kind']=='give']
        gathers = [e for e in events if e['kind']=='gather']
        keys = ('asked','awake_next','hidden','visible','speech_attempts','deliveries','transfers')
        counts = {k:r['counts'][k] for k in keys}
        assert all(type(v) is int for v in counts.values())
        days.append(dict(day=r['day'],arm=r['arm'],balances=[r['after'][n]['energy'] for n in code],
                         energy=sum(e['got'] for e in gathers if e['what']=='energy'),
                         gathers=len(gathers),gives=gives,**counts))
    for arm in {r['arm'] for r in rows}:
        a = [d for d in days if d['arm']==arm]
        t = report[arm]['totals']
        assert t['gather_cost'] == 20*sum(d['gathers'] for d in a)
        assert t['harvest'] == sum(d['energy'] for d in a)
        assert t['awake'] == sum(d['awake_next'] for d in a)
        for n,k in code.items():
            m = report[arm]['seats'][k]
            opening = next(r for r in rows if r['arm']==arm)['before'][n]['energy']
            dropped = sum(r['pre_upkeep'][n]['energy'] for r in rows if r['arm']==arm
                          and not r['before'][n]['gone'] and r['after'][n]['gone'])
            assert opening+m['harvest']+m['energy_received']-m['energy_sent']-m['ground_energy']-sum(
                m[key] for key in ('move_cost','speech_cost','gather_cost','upkeep'))-dropped == m['closing_energy']
    return dict(report=report,days=days)


if __name__ == '__main__':
    import sys
    print(json.dumps(export(Path(sys.argv[1]), int(sys.argv[2])),indent=2))
