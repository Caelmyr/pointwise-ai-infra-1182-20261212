from fractions import Fraction

from ..values import label, record
from ..plates.api import stock
from .api import scan


def inventory(log, data):
    record(data, ('glass',))
    glass = label(data['glass'])
    plate = stock(log, glass)['body']
    issued = log.series(glass, 'pick')
    departed = {row['body']['request']['order'] for row in issued}
    values = []
    for name, physical in plate['cuts'].items():
        values.append({'order': name, 'mark': physical['mark'], 'issued': name in departed})
    return {'shape': plate['shape'], 'cuts': sorted(values, key=lambda row: (Fraction(row['mark']), row['order']))}


def extent(log, data):
    record(data, ('glass',))
    values = [Fraction(row['native']) for row in scan(log, data)['impressions']]
    if not values:
        return {'range': None, 'distinct': 0}
    return {'range': [str(min(values)), str(max(values))], 'distinct': len(set(values))}


def provenance(log, data):
    from ..survey.api import certificate
    from ..takes.api import receipt
    from ..seats.api import live

    record(data, ('glass', 'token'))
    glass, token = label(data['glass']), label(data['token'])
    note = receipt(log, data)
    body = note['body']
    actual = live(log, glass, note['step'])
    evidence = certificate(log, glass, actual['body']['certificate'])
    plate = stock(log, glass)
    names = [actual['body']['certificate'], body['certificate']]
    return {'take-step': note['step'], 'actual-seat': actual['body']['seat'],
            'binding-agrees': names[0] == names[1] and actual['step'] == body['opening'],
            'opening': actual, 'certificate': evidence, 'plate-step': plate['step'],
            'bench-step': plate['body']['mounted_at']}


def stock_residual(log, data):
    from ..orders.api import catalog
    from ..seats.api import live
    from ..seats.contracts import admits
    from ..survey.api import certificate
    from ..survey.contracts import native_at

    record(data, ('glass',))
    glass = label(data['glass'])
    registered = catalog(log, glass)
    plate = stock(log, glass)['body']
    active = live(log, glass)
    proof = certificate(log, glass, active['body']['certificate'])
    completed = {row['body']['request']['order'] for row in log.series(glass, 'pick')}
    output = {'ready': [], 'out-of-window': [], 'uncovered': []}
    for order in registered['cuts']:
        name = order['name']
        if name in completed:
            continue
        if name not in plate['cuts']:
            output['uncovered'].append(name)
            continue
        current = native_at(proof['body'], order['mark'])
        bucket = 'ready' if admits(active['body'], current) else 'out-of-window'
        output[bucket].append({'order': name, 'predicted-native': str(current)})
    return {'glass': glass, 'certificate': proof['name'], **output}


def discontinuity(log, data):
    from ..seats.api import live

    record(data, ('glass',))
    glass = label(data['glass'])
    stock(log, glass)
    partitions = {}
    for receipt in log.series(glass, 'pick'):
        actual = live(log, glass, receipt['step'])
        body = receipt['body']
        summary = partitions.setdefault(actual['step'], {'seat': actual['body']['seat'], 'total': 0, 'misbound': []})
        summary['total'] += 1
        if body['opening'] != actual['step'] or body['certificate'] != actual['body']['certificate']:
            summary['misbound'].append(receipt['name'])
    return {'installations': [{'opening': step, **partitions[step]} for step in sorted(partitions)]}
