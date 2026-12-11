from ..plates.api import stock
from ..plates.contracts import read_as
from ..values import label, record
from .api import receipt


def media(log, data):
    record(data, ('glass', 'token', 'reader'))
    reader = label(data['reader'])
    found = receipt(log, {name: data[name] for name in ('glass', 'token')})
    payload = bytes.fromhex(found['body']['payload'])
    return {'step': found['step'], 'impression': read_as(payload, reader), 'bytes': len(payload)}


def packing(log, data):
    record(data, ('glass',))
    glass = label(data['glass'])
    plate = stock(log, glass)['body']
    receipts = log.series(glass, 'pick')
    remaining = set(plate['cuts']) - {row['body']['request']['order'] for row in receipts}
    size = sum(len(bytes.fromhex(row['body']['payload'])) for row in receipts)
    return {'plate': plate['edition'], 'sent': len(receipts), 'remaining': sorted(remaining), 'sent_bytes': size}


def receiver_ledger(log, data):
    record(data, ('glass',), ('reader',))
    glass = label(data['glass'])
    stock(log, glass)
    target = label(data['reader']) if 'reader' in data else None
    readers = {}
    for entry in log.series(glass, 'pick'):
        note = entry['body']
        reader = note['request']['reader']
        if target is not None and target != reader:
            continue
        raw = bytes.fromhex(note['payload'])
        physical = read_as(raw, reader)
        pointer = readers.setdefault(reader, {'reader': reader, 'orders': [], 'media-bytes': 0, 'openings': []})
        pointer['media-bytes'] += len(raw)
        pointer['orders'].append({'order': note['request']['order'], 'at': physical['native']})
        if note['opening'] not in pointer['openings']:
            pointer['openings'].append(note['opening'])
    return {'readers': [readers[name] for name in sorted(readers)]}


def history_for_cut(log, data):
    from ..orders.api import cut_named
    from .api import issuance

    record(data, ('glass', 'order'))
    glass, name = label(data['glass']), label(data['order'])
    cut = cut_named(log, glass, name)
    guide = stock(log, glass)
    item = guide['body']['cuts'].get(name)
    return {'order': cut, 'covered': item is not None, 'edition': guide['name'],
            'receipt': issuance(log, glass, name) if item is not None else None}


def opening_receipts(log, data):
    record(data, ('glass', 'certificate'))
    glass, name = label(data['glass']), label(data['certificate'])
    from ..values import missing

    stamp = log.one(glass, 'seat', name)
    if stamp is None:
        raise missing('opening')
    order = []
    for row in log.series(glass, 'pick'):
        body = row['body']
        if body['opening'] == stamp['step']:
            order.append({'token': row['name'], 'step': row['step'], 'order': body['request']['order']})
    return {'opening': stamp['step'], 'certificate': name, 'takes': order}


def plate_usage(log, data):
    from fractions import Fraction

    record(data, ('glass',))
    glass = label(data['glass'])
    panel = stock(log, glass)['body']
    rows = log.series(glass, 'pick')
    issued = {entry['body']['request']['order']: entry['body'] for entry in rows}
    per_mark = {}
    for name, cut in panel['cuts'].items():
        point = cut['mark']
        totals = per_mark.setdefault(point, {'mark': point, 'sent': 0, 'waiting': 0, 'bytes': 0})
        if name not in issued:
            totals['waiting'] += 1
            continue
        totals['sent'] += 1
        totals['bytes'] += len(bytes.fromhex(issued[name]['payload']))
    return {'plate': panel['edition'], 'usage': [per_mark[mark] for mark in sorted(per_mark, key=Fraction)]}
