"""OPEN1 descriptive accounting. Input is a list of private daily JSON rows.

Seat codes follow sorted native names, consistently across forks. Amounts are
hundredths. Coverage counts next mornings. Contacts at opening are directed
awake pairs within hearing range, irrespective of energy or intent. A return
edge means a sender reached someone whose message they saw that morning.
It is a direction and timing check, never a semantic judgment about replies.
"""
from collections import Counter


def _access(row, code):
    a = row['access']
    out = {}
    for n, seat in a['seats'].items():
        options = seat['options']
        out[code[n]] = dict(best_net=max((x['net'] for x in options), default=None),
                            break_even=any(x['net'] == 0 for x in options),
                            profitable=any(x['net'] > 0 for x in options))
    return dict(day=row['day'], seats=out, distinct_cover=a['distinct_count'],
                distinct_profitable=len(a['profitable_matching']))


def _period(rows, code, initial_mail):
    # The shared history can leave unread deliveries for both forks.
    mail = {n: list(initial_mail.get(n, [])) for n in code}
    metrics = ('awake asleep sleep_onsets recoveries deaths decisions harvest move_cost '
               'speech_cost gather_cost upkeep opening_contacts speech_attempts '
               'contact_slots deliveries visible hidden transfers_sent transfers_received '
               'energy_sent energy_received ground_drops ground_energy self_visible self_hidden next_view_return_edges')
    seats = {n: dict.fromkeys(metrics.split(), 0) for n in code}
    access, edges, awake = [], Counter(), {}
    for row in rows:
        day = row['day']
        viewed = set()
        if row['access'] is not None:
            access.append(_access(row, code))
        for n, m in seats.items():
            first, last = row['before'][n], row['after'][n]
            m['awake'] += int(last['awake'])
            m['asleep'] += int(not last['awake'] and not last['gone'])
            m['sleep_onsets'] += int(first['awake'] and not last['awake'])
            m['recoveries'] += int(not first['awake'] and last['awake'])
            m['deaths'] += int(not first['gone'] and bool(last['gone']))
            m['closing_energy'] = last['energy']
            if last['awake']:
                m['upkeep'] += row['pre_upkeep'][n]['energy'] - last['energy']
            if not first['awake']:
                continue
            m['decisions'] += 1
            m['opening_contacts'] += len(row['audience'][n])
            arrivals = mail[n][-12:]
            mail[n] = []
            hidden = row['hidden'][n]
            if hidden != (len(arrivals) if row['arm'] == 'hidden' else 0):
                raise ValueError('masked delivery mismatch')
            m['hidden'] += hidden
            m['visible'] += len(arrivals)-hidden
            m['self_hidden' if hidden else 'self_visible'] += arrivals.count(n)
            if not hidden:
                viewed.update((n, origin) for origin in arrivals if origin != n)
            for act, result in zip(row['actions'][n], row['results'][n], strict=True):
                kind = act['do']
                if kind in ('move', 'say', 'gather'):
                    key = 'speech' if kind == 'say' else kind
                    m[key+'_cost'] -= result['energy_delta']
                if kind == 'say':
                    m['speech_attempts'] += 1
                    m['contact_slots'] += int(any(row['before'][q]['awake']
                                                  for q in result['within']))
        delivered = set()
        for event in row['events']:
            kind = event['kind']
            if kind not in ('say', 'give', 'gather'):
                continue
            n = event['by']
            if kind == 'gather':
                if event['what'] == 'energy':
                    seats[n]['harvest'] += event['got']
                    # A gather's energy delta already includes the harvested energy.
                    seats[n]['gather_cost'] += event['got']
            elif kind == 'say':
                for q in event['to']:
                    mail[q].append(n)
                    seats[n]['deliveries'] += 1
                    edges[code[n]+'->'+code[q]] += 1
                    delivered.add((n, q))
            else:
                q = event['to']
                amount = event['units'] if event['what'] == 'energy' else 0
                if q == 'the ground':
                    seats[n]['ground_drops'] += 1
                    seats[n]['ground_energy'] += amount
                else:
                    seats[n]['transfers_sent'] += 1
                    seats[q]['transfers_received'] += 1
                    seats[n]['energy_sent'] += amount
                    seats[q]['energy_received'] += amount
        for n, q in delivered & viewed:
            seats[n]['next_view_return_edges'] += 1
        awake[day+1] = sum(bool(p['awake']) for p in row['after'].values())
        if awake[day+1] != row['counts']['awake_next']:
            raise ValueError('awake status mismatch')
    totals = {k: sum(m[k] for m in seats.values()) for k in metrics.split()}
    for key in ('hidden', 'visible', 'deliveries', 'speech_attempts'):
        if totals[key] != sum(r['counts'][key] for r in rows):
            raise ValueError('communication count mismatch')
    return dict(totals=totals, seats={code[n]: m for n, m in seats.items()},
                lowest_awake=min(m['awake'] for m in seats.values()),
                access=access, edges=dict(edges)), awake, mail


def summarize(rows):
    """Report a complete paired prefix. Never impute unobserved days."""
    by = {arm: {} for arm in ('shared', 'intact', 'hidden')}
    for r in rows:
        arm, day = r['arm'], r['day']
        if (arm not in by or day in by[arm] or not 1 <= day <= 30
                or (day <= 6) != (arm == 'shared')):
            raise ValueError('invalid or duplicate day')
        by[arm][day] = r
    shared, intact, hidden = (by[k] for k in ('shared', 'intact', 'hidden'))
    if (not shared or set(shared) != set(range(1, len(shared)+1))
            or set(intact) != set(hidden) or set(intact) != set(range(7, 7+len(intact)))
            or (intact and len(shared) != 6)):
        raise ValueError('expected complete paired prefix')
    code = {n: str(i+1) for i, n in enumerate(sorted(shared[1]['before']))}
    if len(code) != 3:
        raise ValueError('expected three seats')
    base, _, pending = _period([shared[d] for d in sorted(shared)], code, {})
    out = dict(shared=base, paired_days=len(intact), complete=len(intact)==24,
               primary=None, windows={}, exposure='pending')
    if not intact:
        return out
    mornings = {}
    for arm in ('intact', 'hidden'):
        out[arm], mornings[arm], _ = _period([by[arm][d] for d in sorted(intact)], code, pending)
    out['exposure'] = 'exposed' if out['hidden']['totals']['hidden'] > out['hidden']['totals']['self_hidden'] else 'unexposed'
    out['divergent_days'] = {key: [d for d in sorted(intact) if intact[d][key] != hidden[d][key]]
                             for key in ('weather_before', 'weather', 'order')}
    def contrast(start, end):
        a, b = [sum(x[d] for d in range(start, end+1)) for x in mornings.values()]
        return dict(intact=a, hidden=b, difference=a-b, ceiling=3*(end-start+1))
    for start in (8, 14, 20, 26):
        if start > max(intact)+1:
            break
        end = min(start+5, max(intact)+1)
        out['windows'][f'{start}-{end}'] = contrast(start, end)
    out['prefix'] = contrast(8, max(intact)+1)
    if out['complete']:
        out['primary'] = out['prefix'].copy()
    return out
