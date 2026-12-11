from fractions import Fraction

from ..orders.api import catalog
from ..values import label, many, measure, record
from .api import live
from .contracts import admits


def sight(log, data):
    record(data, ('glass', 'native'))
    glass = label(data['glass'])
    row = live(log, glass)
    positions = [measure(x) for x in many(data['native'], 1, 48)]
    body = row['body']
    return {'seat': body['seat'], 'step': row['step'],
            'checked': [{'native': str(x), 'inside': admits(body, x)} for x in positions]}


def travel(log, data):
    record(data, ('glass',))
    glass = label(data['glass'])
    catalog(log, glass)
    out = []
    for row in log.series(glass, 'seat'):
        body = row['body']
        low, high = (Fraction(body[key]) for key in ('low', 'high'))
        out.append({'step': row['step'], 'seat': body['seat'], 'certificate': body['certificate'],
                    'width': str(high-low), 'midpoint': str((high+low)/2)})
    return {'openings': out}


def clearance(log, data):
    from ..values import invalid

    record(data, ('glass', 'low', 'high'))
    glass = label(data['glass'])
    start, stop = measure(data['low']), measure(data['high'])
    if start > stop:
        raise invalid('part footprint is inverted')
    opening = live(log, glass)
    body = opening['body']
    left = start - Fraction(body['low'])
    right = Fraction(body['high']) - stop
    return {'seat': body['seat'], 'opening': opening['step'], 'left-clearance': str(left),
            'right-clearance': str(right), 'fits': min(left, right) >= 0}


def installation_delta(log, data):
    from ..values import missing

    record(data, ('glass', 'certificate'))
    glass, name = label(data['glass']), label(data['certificate'])
    row = log.one(glass, 'seat', name)
    if row is None:
        raise missing('installation by certificate')
    previous = live(log, glass, row['step']-1) if row['body']['previous'] is not None else None
    current = row['body']
    if previous is None:
        return {'opening': row['step'], 'previous': None, 'same-seat': None, 'change': None}
    old = previous['body']
    same = current['seat'] == old['seat']
    change = None
    if same:
        old_low = Fraction(old['low'])
        old_high = Fraction(old['high'])
        new_low = Fraction(current['low'])
        new_high = Fraction(current['high'])
        shared_low = max(old_low, new_low)
        shared_high = min(old_high, new_high)
        change = {'left-shift': str(new_low-old_low), 'right-shift': str(new_high-old_high),
                  'shared': [str(shared_low), str(shared_high)] if shared_low <= shared_high else None}
    return {'opening': row['step'], 'previous': previous['step'], 'same-seat': same, 'change': change}


def witness(log, data):
    from ..survey.api import certificate

    record(data, ('glass',))
    glass = label(data['glass'])
    opening = live(log, glass)
    proof = certificate(log, glass, opening['body']['certificate'])
    marked = [{'at': value, 'allowed': admits(opening['body'], Fraction(value))}
              for value in proof['body']['points']]
    return {'opening': opening['step'], 'certificate': proof['name'], 'anchor-access': marked}


def record_bounds(log, data):
    from ..values import missing

    record(data, ('glass', 'seat'))
    glass, seat = label(data['glass']), label(data['seat'])
    catalog(log, glass)
    rows = [row for row in log.series(glass, 'seat') if row['body']['seat'] == seat]
    if not rows:
        raise missing('history of requested seat')
    low, high = (Fraction(rows[0]['body'][key]) for key in ('low', 'high'))
    core_l, core_r = low, high
    for entry in rows[1:]:
        body = entry['body']
        left, right = Fraction(body['low']), Fraction(body['high'])
        low = min(low, left)
        high = max(high, right)
        core_l = max(core_l, left)
        core_r = min(core_r, right)
    return {'seat': seat, 'visits': len(rows), 'overall': [str(low), str(high)],
            'common': [str(core_l), str(core_r)] if core_l <= core_r else None}
