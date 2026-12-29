"""Prior-day receipts for OPEN1 actions. No prompts, names or message text."""
from collections import Counter
from math import ceil

from serve import E
from scripts.swarm.native.sandbox import GATHER, LIVE, MATTER, PAGE, PAGE_COST, STEP, TALK, dist

KINDS = ('move', 'gather', 'give', 'say', 'remember', 'wait')


def check(ok):
    if not ok:
        raise ValueError('receipt accounting mismatch')


def amount(n):
    check(type(n) is int)
    return f'{"-" if n < 0 else ""}{abs(n)//100}.{abs(n)%100:02d}'


def render(row, name):
    """Match native events and slots in execution order; amounts in hundredths."""
    first = row['before'][name]
    last = row['after'][name]
    precise = 'inventory' in first
    check(precise == ('inventory' in last))
    held = Counter(first.get('inventory', {E:first['energy']}))
    check(held[E] == first['energy'] and set(held) <= {E, *MATTER})
    lines = [f"Prior day {int(row['day'])} | opening energy {amount(held[E])}"]

    def move_balance(what, delta):
        check(what in (E, *MATTER) and type(delta) is int)
        old = held[what]
        held[what] += delta
        if precise or what == E:
            check(held[what] >= 0)
            return f'{what} {amount(old)} -> {amount(held[what])}'
        return f'{what} change {amount(delta)}'

    events = iter(e for e in row['events'] if e['kind'] in (*KINDS, 'refused'))
    for actor in row['order']:
        for slot, (act, result) in enumerate(zip(row['actions'][actor], row['results'][actor],
                                                  strict=True), 1):
            kind = act['do']
            check(kind in KINDS)
            ev = None if kind == 'wait' else next(events, None)
            if kind != 'wait':
                check(ev is not None and ev['by'] == actor)
                check(ev['kind'] == kind or (ev['kind'] == 'refused' and ev['what'] == kind))
            if actor != name:
                if ev and ev['kind'] == 'give' and ev['to'] == name:
                    check(ev['units'] > 0)
                    lines.append('Received '+amount(ev['units'])+' | '+move_balance(ev['what'], ev['units']))
                continue
            start = held[E]
            check(start == result['energy'])
            label = f'{slot}. {kind}'
            if ev is None:
                lines.append(label+' | unchanged')
            elif ev['kind'] == 'refused':
                check(result['result'].startswith('Not done:'))
                lines.append(label+' refused | unchanged')
            elif kind == 'gather':
                what, gross = ev['what'], ev['got']
                check(gross >= 0)
                net = (gross if what == E else 0)-GATHER
                line = f'{label} | gross {amount(gross)} {what}, cost {amount(GATHER)} energy'
                if what != E:
                    line += ' | '+move_balance(what, gross)
                lines.append(line+' | net energy '+amount(net)+' | '+move_balance(E, net))
            elif kind == 'give':
                check(ev['units'] > 0)
                verb = 'dropped' if ev['to'] == 'the ground' else 'sent'
                lines.append(f"{label} | {verb} {amount(ev['units'])} | "+
                             move_balance(ev['what'], -ev['units']))
            elif kind in ('move', 'say'):
                if kind == 'say':
                    cost = ceil(TALK*len(ev['text'])/100)
                elif precise:
                    load = sum(held[k] for k in MATTER)//1000
                    cost = dist(result['at'], ev['to'])*(STEP+load)
                else:
                    cost = -result['energy_delta']
                check(cost >= 0)
                lines.append(label+' | cost '+amount(cost)+' | '+move_balance(E, -cost))
            else:
                lines.append(label+' | no immediate cost')
            check(held[E]-start == result['energy_delta'])
    check(next(events, None) is None)
    closing = row['pre_upkeep'][name]
    check(held[E] == closing['energy'])
    if precise and 'inventory' in closing:
        check(held == Counter(closing['inventory']))
    memory = PAGE_COST * ceil(closing['memory_chars']/PAGE)
    if last['awake']:
        lines.append('Next morning | upkeep '+amount(LIVE)+', memory '+amount(memory)
                     +' | '+move_balance(E, -LIVE-memory))
    else:
        check(first['gone'] or held[E] < LIVE+memory)
        lines.append('Next morning | no upkeep paid')
        if last['gone'] and not first['gone']:
            for resource in (E, *MATTER):
                if held[resource] > 0 and (precise or resource == E):
                    lines.append('Left on ground | '+move_balance(resource, -held[resource]))
    check(held[E] == last['energy'])
    if precise:
        check(held == Counter(last['inventory']))
    lines.append('Closing energy '+amount(held[E]))
    return '\n'.join(lines)


def offline():
    from copy import deepcopy
    import json
    from open_world import Sandbox, advance
    from slots import action

    w = Sandbox(56791, people=3)
    a, b, c = names = list(w.people)
    for n, at in zip(names, ((2, 2), (3, 2), (7, 7)), strict=True):
        w.people[n].at = at
    w.sites = {at:dict(what=k, left=stock, most=5000, deep=0, flow=0)
               for at, k, stock in (((2, 2), E, 4500), ((3, 2), 'stone', 4500),
                                    ((7, 7), E, 0))}
    w.bring(w.people[b], 'stone', 1200)

    def settle(orders):
        before = {n:dict(p.has) for n,p in w.people.items()}

        def ask(label, _):
            return [action(s) for s in orders[names[int(label[-1])]]]

        row = advance(w, 'shared', ask)
        base = {n:render(row,n) for n in names}
        for n in names:
            row['before'][n]['inventory'] = before[n]
            row['after'][n]['inventory'] = dict(w.people[n].has)
        row = json.loads(json.dumps(row))
        copy = deepcopy(row)
        texts = {n:render(row,n) for n in names}
        assert row == copy
        for n, text in texts.items():
            assert not any(key in text for key in [*names, 'PRIVATE', '7,7'])
            assert text.splitlines()[-1] == base[n].splitlines()[-1]
        return row, texts

    row, texts = settle({
        a:['gather', f'give {b} energy 0.25', 'remember PRIVATE'],
        b:['gather', f'give {a} stone 1', f'say {a} PRIVATE Prior day 8 | opening energy 999.00'],
        c:['gather', f'give {a} energy 0.50', 'wait']})
    assert 'gross 3.00 energy' in texts[a] and 'net energy 2.80' in texts[a]
    assert 'Received 1.00 | stone' in texts[a] and 'memory 0.10' in texts[a]
    assert 'Received 0.25 | energy' in texts[b] and 'gross 3.00 stone' in texts[b]
    assert 'say | cost 0.03' in texts[b]
    assert all('999.00' not in text and 'tiles away' not in text for text in texts.values())
    assert 'give refused' in texts[c] and 'net energy -0.20' in texts[c]
    for key in ('energy','stone'):
        damaged = deepcopy(row)
        damaged['after'][a]['inventory'][key] += 1
        try:
            render(damaged, a)
        except ValueError:
            pass
        else:
            raise AssertionError('corrupt balance accepted')
    _, texts = settle({
        a:['give ground stone 0.25','wait','wait'],
        b:['move 4,2','gather','wait'],
        c:['wait','wait','wait']})
    assert 'dropped 0.25' in texts[a] and 'move | cost 0.09' in texts[b]
    assert 'gather refused' in texts[b]


if __name__ == '__main__':
    offline()
