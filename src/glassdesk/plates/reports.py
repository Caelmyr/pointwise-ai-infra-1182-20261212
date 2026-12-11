from fractions import Fraction
import hashlib

from ..values import invalid, label, measure, record, wire
from .api import stock
from .contracts import Impression, READERS, read_as


def die(log, data):
    record(data, ('glass', 'reader'))
    plate = stock(log, label(data['glass']))['body']
    shape = plate['shape']
    sample = min(plate['cuts'].values(), key=lambda row: Fraction(row['mark']))
    payload = Impression(shape, Fraction(sample['native'])).press()
    return {'shape': shape, 'reader': READERS[shape], 'readback': read_as(payload, label(data['reader'])),
            'stock_codes': sorted(plate['cuts']), 'first_impression': payload.hex()}


def seal(log, data):
    record(data, ('glass',))
    plate = stock(log, label(data['glass']))['body']
    raw = {key: value for key, value in plate.items() if key != 'seal'}
    expected = hashlib.sha256(wire(raw).encode()).hexdigest()
    return {'seal': plate['seal'], 'valid': expected == plate['seal']}


def layout(log, data):
    from ..orders.api import catalog

    record(data, ('glass',))
    glass = label(data['glass'])
    panel = stock(log, glass)['body']
    plan = catalog(log, glass)
    stations = []
    for cut in plan['cuts']:
        recorded = panel['cuts'].get(cut['name'])
        stations.append({'order': cut['name'], 'mark': cut['mark'], 'covered': recorded is not None,
                         'bench-native': recorded['native'] if recorded else None})
    return {'plate': panel['edition'], 'shape': panel['shape'], 'stations': stations}


def window(log, data):
    record(data, ('glass', 'low', 'high'))
    low, high = measure(data['low']), measure(data['high'])
    if high < low:
        raise invalid('plate window must be ordered')
    plate = stock(log, label(data['glass']))['body']
    result = []
    for item, cut in plate['cuts'].items():
        native = Fraction(cut['native'])
        if low <= native <= high:
            result.append({'order': item, 'mark': cut['mark'], 'bench-native': cut['native']})
    result.sort(key=lambda row: (Fraction(row['bench-native']), row['order']))
    return {'seat-step': plate['mounted_at'], 'count': len(result), 'cuts': result}


def impression_probe(log, data):
    from ..values import missing

    record(data, ('glass', 'order', 'reader'))
    panel = stock(log, label(data['glass']))['body']
    entry = panel['cuts'].get(label(data['order']))
    if entry is None:
        raise missing('bench impression')
    payload = Impression(panel['shape'], Fraction(entry['native'])).press()
    result = read_as(payload, label(data['reader']))
    return {'plate': panel['edition'], 'measured-at': panel['mounted_at'], 'decoded': result,
            'media-bytes': len(payload), 'payload': payload.hex()}


def impressions(log, data):
    from ..values import many, missing

    record(data, ('glass', 'orders', 'reader'))
    glass = label(data['glass'])
    names = [label(value) for value in many(data['orders'], 1, 48)]
    if len(set(names)) != len(names):
        raise invalid('each cut may appear only once in a specimen strip')
    panel = stock(log, glass)['body']
    reader = label(data['reader'])
    payloads = []
    for order in names:
        cut = panel['cuts'].get(order)
        if cut is None:
            raise missing('bench impression ' + order)
        payload = Impression(panel['shape'], Fraction(cut['native'])).press()
        payloads.append({'order': order, 'decoded': read_as(payload, reader), 'bytes': len(payload),
                         'part-sha': hashlib.sha256(payload).hexdigest()})
    return {'edition': panel['edition'], 'size': sum(part['bytes'] for part in payloads), 'parts': payloads}
