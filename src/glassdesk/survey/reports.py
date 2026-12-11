from fractions import Fraction

from ..orders.api import catalog
from ..values import label, measure, record
from .api import certificate
from .contracts import native_at


def reading(log, data):
    record(data, ('glass', 'certificate', 'mark'))
    glass, name = label(data['glass']), label(data['certificate'])
    mark = measure(data['mark'])
    calibrated = certificate(log, glass, name)['body']
    result = calibrated['positions'].get(str(mark))
    return {'seat': calibrated['seat'], 'certificate': name, 'mark': str(mark), 'at': result}


def logbook(log, data):
    record(data, ('glass',), ('seat',))
    glass = label(data['glass'])
    catalog(log, glass)
    seat = label(data['seat']) if 'seat' in data else None
    entries = log.series(glass, 'calibrate')
    return {'certificates': [row for row in entries if seat is None or row['body']['seat'] == seat]}


def disagreement(log, data):
    from ..values import Refusal

    record(data, ('glass', 'first', 'second'))
    glass = label(data['glass'])
    earlier = certificate(log, glass, label(data['first']))
    later = certificate(log, glass, label(data['second']))
    if earlier['body']['seat'] != later['body']['seat']:
        raise Refusal('seat-mismatch', 'native units from different seats must be viewed separately')
    anchors = catalog(log, glass)['anchors']
    differences = []
    largest = Fraction(0)
    for mark, a, b in zip(anchors, earlier['body']['points'], later['body']['points']):
        offset = Fraction(b) - Fraction(a)
        largest = max(largest, abs(offset))
        differences.append({'mark': mark, 'first': a, 'second': b, 'offset': str(offset)})
    return {'seat': earlier['body']['seat'], 'unchanged': not largest, 'largest': str(largest),
            'anchors': differences}


def directed_ticks(log, data):
    from ..values import invalid, many

    record(data, ('glass', 'certificate', 'marks'))
    glass, name = label(data['glass']), label(data['certificate'])
    marks = list(map(measure, many(data['marks'], 2, 48)))
    anchors = catalog(log, glass)['anchors']
    low, high = Fraction(anchors[0]), Fraction(anchors[-1])
    if any(point < low or point > high for point in marks) or sorted(set(marks)) != marks:
        raise invalid('ticks must increase inside the glass register')
    item = certificate(log, glass, name)['body']
    if any(str(mark) not in item['positions'] for mark in marks):
        raise invalid('native travel requires registered measurement stations')
    mapped = [native_at(item, mark) for mark in marks]
    edges = []
    for a, b, x, y in zip(marks, marks[1:], mapped, mapped[1:]):
        edges.append({'from': str(a), 'to': str(b), 'native-gap': str(y-x)})
    return {'certificate': name, 'seat': item['seat'], 'ticks': edges,
            'total-travel': str(mapped[-1]-mapped[0])}


def brackets(log, data):
    record(data, ('glass', 'certificate', 'native'))
    glass, name = label(data['glass']), label(data['certificate'])
    target = measure(data['native'])
    body = certificate(log, glass, name)['body']
    plan = catalog(log, glass)
    lower, upper = None, None
    for mark, observed in zip(plan['anchors'], body['points']):
        here = Fraction(observed)
        evidence = {'mark': mark, 'native': observed}
        if here <= target:
            lower = evidence
        if here >= target:
            upper = evidence
            break
    return {'certificate': name, 'seat': body['seat'], 'native': str(target), 'lower': lower, 'upper': upper}
