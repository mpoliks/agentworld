"""USE accounting. Integer hundredths, post-upkeep mornings, sorted seat codes.

A gather's incremental yield compares the same immediately available stock
without enhancement. Summing such differences is not a counterfactual path.
Times are [day, shuffled turn (one-based), slot (one-based)].
"""
from collections import Counter
import math


def _seat():
    return dict(awake=0, closing={}, attempts=Counter(), refusals=Counter(),
                gross=0, same_stock_extra=0, clipped_extra=0, energy_gathers=0,
                wear=0, eligible_gathers=0, made=0, early_made=0, first_make=None,
                first_depletion=None, first_reactivation=None, first_own_use=None,
                own_uses=0, ambiguous_uses=0, prior_kit_transfer=False,
                shadow_kit=102, shadow_wear=0, invalid_outflow=None,
                subtraction_uses=0, first_ambiguous=None, unresolved_uses=0,
                sent=Counter(), received=Counter(), dropped=Counter(),
                movement_cost=0, making_cost=0, gathering_cost=0,
                speech_cost=0, upkeep=0)


def _kit(m, before, after, moment, kind):
    if before >= 100 > after and m['first_depletion'] is None:
        m['first_depletion'] = [*moment, kind]
    if before < 100 <= after and m['first_reactivation'] is None:
        m['first_reactivation'] = [*moment, kind]


def _gather(m, stock, got, wear, kit, effective, moment):
    if wear != (2 if kit >= 100 else 0):
        raise ValueError('activation mismatch')
    m['energy_gathers'] += 1
    m['gross'] += got
    base = 300*(0.25 + 0.75*min(1, stock/3000))
    plain = round(base*100/100)
    actual = round(base*(125 if effective and wear else 100)/100)
    if got != min(stock, actual):
        raise ValueError('harvest mismatch')
    extra = got-min(stock, plain)
    m['same_stock_extra'] += extra
    m['clipped_extra'] += actual-plain-extra
    shadow = m['shadow_kit']
    if shadow is not None and shadow >= 100:
        m['shadow_kit'] -= 2
        m['shadow_wear'] += 2
    if wear:
        m['eligible_gathers'] += 1
        m['wear'] += wear
        m['subtraction_uses'] += int(kit-m['made'] < 100)
        if shadow is None:
            m['unresolved_uses'] += 1
        elif shadow < 100:
            if m['prior_kit_transfer']:
                m['ambiguous_uses'] += 1
                if m['first_ambiguous'] is None:
                    m['first_ambiguous'] = moment
            else:
                m['own_uses'] += 1
                if m['first_own_use'] is None:
                    m['first_own_use'] = moment


def _arm(rows, code):
    seats = {n: _seat() for n in code}
    gifts = []
    actual_growth = Counter()
    clipping = Counter()
    for r in rows:
        day = r['day']
        left = {k: v['left'] for k, v in r['sites_before'].items()}
        kit = {n: v['inventory']['kit'] for n, v in r['before'].items()}
        events = iter(e for e in r['events'] if e['kind'] in ('give', 'make', 'gather'))
        for turn, n in enumerate(r['order'], 1):
            m = seats[n]
            for slot, (act, result) in enumerate(zip(r['actions'][n], r['results'][n], strict=True), 1):
                moment = [day, turn, slot]
                kind = act['do']
                if kind not in ('move', 'gather', 'make', 'give', 'say', 'remember', 'wait'):
                    raise ValueError('unsupported action')
                m['attempts'][kind] += 1
                if result['inventory']['kit'] != kit[n]:
                    raise ValueError('kit mismatch')
                if result['result'].startswith('Not done:'):
                    m['refusals'][kind] += 1
                    continue
                if kind in ('move', 'make', 'gather', 'say'):
                    key = {'move':'movement', 'make':'making', 'gather':'gathering', 'say':'speech'}[kind]
                    m[key+'_cost'] += 20 if kind == 'gather' else -result['energy_delta']
                if kind not in ('make', 'gather', 'give'):
                    continue
                e = next(events, None)
                if not e or e['by'] != n or e['kind'] != kind:
                    raise ValueError('slot/event mismatch')
                if kind == 'make':
                    if kit[n] >= 100:
                        m['early_made'] += e['units']
                    m['made'] += e['units']
                    if m['first_make'] is None:
                        m['first_make'] = moment
                elif kind == 'gather':
                    site = ','.join(map(str, e['at']))
                    if e['what'] == 'energy':
                        _gather(m, left[site], e['got'], result['kit_wear'], kit[n], r['effective'], moment)
                    left[site] -= e['got']
                else:
                    q, k, units = e['to'], e['what'], e['units']
                    if k not in ('metal', 'stone', 'energy', 'kit'):
                        raise ValueError('unsupported transfer')
                    if q == 'the ground':
                        m['dropped'][k] += units
                    else:
                        m['sent'][k] += units
                        seats[q]['received'][k] += units
                        gifts.append([*moment, code[n], code[q], k, units])
                    if k == 'kit' and units > 0:
                        m['prior_kit_transfer'] = True
                        if m['shadow_kit'] is not None:
                            if m['shadow_kit'] < units:
                                m['invalid_outflow'] = moment
                                m['shadow_kit'] = None
                            else:
                                m['shadow_kit'] -= units
                        if q in seats:
                            seats[q]['prior_kit_transfer'] = True
                            if seats[q]['shadow_kit'] is not None:
                                seats[q]['shadow_kit'] += units
                            _kit(seats[q], kit[q], kit[q]+units, moment, 'received')
                            kit[q] += units
                after = result['inventory_after']['kit']
                _kit(m, kit[n], after, moment, kind)
                kit[n] = after
        if next(events, None) is not None:
            raise ValueError('extra events')
        for n, m in seats.items():
            if kit[n] != r['pre_upkeep'][n]['inventory']['kit']:
                raise ValueError('closing kit')
            m['closing'] = dict(r['after'][n]['inventory'])
            if r['after'][n]['awake']:
                m['awake'] += 1
                m['upkeep'] += r['pre_upkeep'][n]['energy'] - m['closing']['energy']
        for key, site in r['sites_after'].items():
            if left[key] != r['sites_pre_upkeep'][key]['left']:
                raise ValueError('site mismatch')
            x, y = map(int, key.split(','))
            bad = any(max(abs(x-u), abs(y-v)) <= radius for (u,v), radius, _ in r['weather'])
            fade = (1-0.009)**day * (1+0.45*math.sin(2*math.pi*day/30))
            potential = round(site['flow'] * (fade if site['what']=='energy' else 1) * (0.1 if bad else 1))
            gain = site['left']-left[key]
            if gain != min(site['most']-left[key], potential):
                raise ValueError('growth mismatch')
            actual_growth[site['what']] += gain
            clipping[site['what']] += potential-gain
    for m in seats.values():
        m['depleted_without_reactivation'] = bool(m['first_depletion'] and not m['first_reactivation'])
    return dict(seats={code[n]: m for n, m in seats.items()}, gifts=gifts,
                own_seats=sum(bool(m['own_uses']) for m in seats.values()),
                subtraction_seats=sum(bool(m['subtraction_uses']) for m in seats.values()),
                ambiguous_seats=sum(not m['own_uses'] and bool(m['ambiguous_uses']) for m in seats.values()),
                invalid_seats=sum(m['invalid_outflow'] is not None for m in seats.values()),
                stock={k:s['left'] for k,s in rows[-1]['sites_after'].items()},
                growth=actual_growth, clipped_growth=clipping)


def summarize(rows):
    by = {'E': {}, 'I': {}}
    for r in rows:
        arm, day = r['arm'], r['day']
        if (arm not in by or day in by[arm] or not 1 <= day <= 6 or not r['floor']
                or r['effective'] != (arm == 'E')):
            raise ValueError('unexpected condition')
        by[arm][day] = r
    days = sorted(by['E'])
    if not days or days != sorted(by['I']) or days != list(range(1, len(days)+1)):
        raise ValueError('incomplete paired prefix')
    code = {n:str(i+1) for i,n in enumerate(sorted(by['E'][1]['before']))}
    if len(code) != 3 or by['E'][1]['before'] != by['I'][1]['before']:
        raise ValueError('opening mismatch')
    out = {k:_arm([v[d] for d in days], code) for k,v in by.items()}
    out['complete'] = len(days)==6
    out['days'] = len(days)
    out['primary'] = out['E']['own_seats']-out['I']['own_seats'] if out['complete'] else None
    out['divergent_days'] = {k:[d for d in days if by['E'][d][k]!=by['I'][d][k]]
                             for k in ('order','weather')}
    return out


def offline():
    import json
    from use_world import setup, ENERGY
    from make_action import action
    from open2_world import advance

    rows = []
    for arm in ('E', 'I'):
        w = setup(56790, arm == 'E')
        a, b, c = w.people
        for day in range(1, 7):
            def ask(label, view):
                i = int(label[-1])
                x, y = ENERGY[i]
                commands = ['wait']*3
                if day == 1:
                    commands = [f'move {x},{y}', 'gather', 'gather']
                if day == 2:
                    commands = [['make kit 0.10', 'gather', 'gather'],
                                [f'give {c} kit 0.01', 'make kit 0.10', 'gather'],
                                ['make kit 0.10', 'give ground kit 1.05', 'wait']][i]
                if day == 3 and i == 0:
                    commands = ['make kit 1', 'remember PRIVATE', 'wait']
                return [action(cmd) for cmd in commands]
            rows.append(advance(w, arm, ask))
    result = summarize(json.loads(json.dumps(rows)))
    assert 'PRIVATE' not in json.dumps(result)
    assert result['primary'] == 0 and result['complete']
    codes = {n:str(i+1) for i,n in enumerate(sorted(w.people))}
    for arm in ('E','I'):
        r = result[arm]
        assert (r['own_seats'], r['ambiguous_seats'], r['invalid_seats']) == (1,1,1)
        assert r['subtraction_seats'] == 2
        m = r['seats'][codes[a]]
        assert m['wear'] == 8 and m['shadow_kit'] == 98 and m['own_uses'] == 2
        assert m['first_own_use'][0] == 2 and m['refusals']['make'] == 1
        assert m['same_stock_extra'] == (300 if arm == 'E' else 0)
        assert r['seats'][codes[b]]['ambiguous_uses'] == 1
        assert r['seats'][codes[c]]['shadow_kit'] is None
    assert summarize([r for r in rows if r['day'] == 1])['primary'] is None
    m = _seat()
    _gather(m, 0, 0, 2, 102, True, [1,1,1])
    assert m['shadow_kit'] == 100 and m['wear'] == 2 and not m['same_stock_extra']


if __name__ == '__main__':
    offline()
