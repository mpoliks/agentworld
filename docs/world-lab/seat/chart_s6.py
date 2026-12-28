"""Render only published paired differences. Run in docs/world-lab/seat."""
from pathlib import Path
import csv
from decimal import Decimal
from statistics import mean, median
from xml.etree import ElementTree

with Path(__file__).with_name('S6.csv').open() as f:
    data = list(csv.DictReader(f))
rows = {(int(r['seed']),r['arm']):r for r in data}
assert len(rows)==len(data)==16
seeds = range(55602,55610)
def diff(seed,k):
    return Decimal(rows[seed,'switch'][k])-Decimal(rows[seed,'continue'][k])

svg=['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="524" viewBox="0 0 960 524" font-family="system-ui,sans-serif" fill="#ecf4f4">',
     '<title>S6 · Energy differences for eight paired maps</title>',
     '<rect width="960" height="524" rx="18" fill="#102535"/>']
def label(x,y,t,size=16,color='#ecf4f4',anchor='start'):
    svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{color}">{t}</text>')
label(30,36,'WORLD LAB   /   S6     •     HOSTED MODEL + SCRIPT     /     8 PAIRED MAPS',16,'#86e4ce')
label(30,78,'Five seats finished with less energy',32)
label(30,108,'Temporary model control minus continuous scripting  ·  Same seat on each map  ·  Energy units')
label(30,151,'Map')
for i,seed in enumerate(seeds):
    label(30,186+i*32,seed)
for x,k,heading in [(268,'energy','Collected on days 5–12'),(692,'end','Stored at end of day 16')]:
    values=[diff(s,k) for s in seeds]
    label(x-119,151,heading,18)
    svg.append(f'<path d="M{x} 161v260" stroke="#90a5b2"/>')
    for i,v in enumerate(values):
        y=180+i*32
        assert abs(v)<30
        color='#86e4ce' if v>0 else '#e9ac73'
        svg.append(f'<path d="M{x} {y}h{v*5}" stroke="{color}" stroke-width="12"/>')
        label(x+247,y+6,f'{v:+.2f}',17,color,'end')
    label(x-119,462,f'Mean {mean(values):+.2f}     Median {median(values):+.2f}',18)
label(30,502,'The script resumed on day 13. The two columns measure different quantities. No human participants.',16,'#bccfd7')
svg.append('</svg>')
result='\n'.join(svg)
ElementTree.fromstring(result)
print(result)
