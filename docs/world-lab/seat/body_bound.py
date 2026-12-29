"""Static R15 inequalities. Read numeric literals only, never load Sandbox code."""
import ast
from pathlib import Path
from math import ceil

source = Path(__file__).resolve().parents[3] / 'scripts/swarm/native/sandbox.py'
values = {}
for stmt in ast.parse(source.read_text()).body:
    if isinstance(stmt, ast.Assign) and isinstance(stmt.targets[0], ast.Tuple):
        keys = [x.id for x in stmt.targets[0].elts]
        if 'BODY' in keys or 'LIVE' in keys:
            values.update(zip(keys,ast.literal_eval(stmt.value),strict=True))
    elif isinstance(stmt, ast.Assign) and getattr(stmt.targets[0],'id',None)=='FULL':
        values['FULL'] = ast.literal_eval(stmt.value)

body, wear, full = (values[k] for k in ('BODY','RUB','FULL'))


def one(parts):
    total = sum(parts)
    return total >= body and 2*(total-max(parts)) >= body


if __name__ == '__main__':
    assert (body,wear,full)==(2400,30,300)
    assert not one([2400]) and not one([1201,1199])
    assert one([1200,1200]) and not one([1200-wear,1200])
    assert one([1230-wear,1200])
    for nights in (1,2,3):
        mass = body+(nights-1)*wear
        gathers = ceil(mass/full)
        commands = gathers+3+2+1+1
        print(nights,mass,gathers,commands,ceil(commands/3))
    assert 8*full-8*values['GATHER'] > 0
    print('one harvest net ceiling after placement, eight gathers and one run',
          full-values['PLACE']-9*values['GATHER']-values['RUN'])
    ceiling = full-values['PLACE']-9*values['GATHER']-values['RUN']-3*values['STEP']
    assert ceiling == -19
    print('including minimum movement',ceiling)
