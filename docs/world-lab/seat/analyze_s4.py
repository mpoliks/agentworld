"""Aggregate completed S4 records only. No raw text in output."""
import csv
import json
from pathlib import Path
import sys

FIELDS = 'map arm seat awake waits moves gathers energy_hundredths messages deliveries refusals first_weather_difference'.split()


def read(path):
    return json.loads(path.read_text())


def summarize(root):
    if not (root/'complete').is_file() or (root/'halt').exists():
        raise ValueError('S4 incomplete')
    for seed in range(55402, 55410):
        histories = [[read(root/f'{seed}-{arm}-{day}.day') for day in range(1,33)]
                     for arm in (1,2)]
        divergence = next((a['day'] for a,b in zip(*histories) if a['weather'] != b['weather']), '')
        seats = histories[0][0]['seats']
        assert len(set(seats)) == 2
        for arm, days in enumerate(histories,1):
            assert all(d['seats']==seats and d['day']==i for i,d in enumerate(days,1))
            for i, name in enumerate(seats,1):
                awake = [d for d in days if name in d['awake']]
                waits = 0
                for d in awake:
                    reply = read(root/f"{seed}-2-{d['day']}-{name}-{arm}.reply")
                    slots = json.loads(reply['choices'][0]['message']['content'])
                    assert set(slots)=={'first','second','third'}
                    waits += all(x=='wait' for x in slots.values())
                events = [e for d in days for e in d['events'] if e.get('by')==name]
                kinds = [e['kind'] for e in events]
                energy = sum(e['got'] for e in events if e['kind']=='gather' and e['what']=='energy')
                yield [seed, arm, i, len(awake), waits, kinds.count('move'), kinds.count('gather'),
                       energy, kinds.count('say'), kinds.count('give'), kinds.count('refused'), divergence]


if __name__=='__main__':
    rows=list(summarize(Path(sys.argv[1])))
    assert len(rows)==32
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(FIELDS)
    writer.writerows(rows)
