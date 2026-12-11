from ..values import label, measure, missing, number, record
from .rules import Glass, matching, span


def catalog(log, glass):
    result = log.one(glass, 'book', 'order')
    if result is None:
        raise missing('glass')
    return result['body']


def book(log, data):
    glass = Glass.parse(data)
    name = label(data['glass'])
    return log.add(name, 'book', 'order', glass.view())


def manifest(log, data):
    record(data, ('glass',))
    name = label(data['glass'])
    return {'glass': name, **catalog(log, name)}


def cut_named(log, glass, cut):
    for entry in catalog(log, glass)['cuts']:
        if entry['name'] == cut:
            return entry
    raise missing('cut ' + cut)


def cuts(log, data):
    record(data, ('glass',), ('low', 'high', 'direct'))
    name = label(data['glass'])
    glass = catalog(log, name)
    begins, ends = span(glass)
    first = measure(data['low']) if 'low' in data else begins
    last = measure(data['high']) if 'high' in data else ends
    direct = data.get('direct')
    if (direct is not None and type(direct) is not bool) or first > last:
        from ..values import invalid
        raise invalid('check cut window and direct selector')
    return {'glass': name, 'cuts': matching(glass, first, last, direct)}


def movements(log, data):
    record(data, ('glass',), ('after', 'limit'))
    name = label(data['glass'])
    catalog(log, name)
    after = number(data.get('after', 0), 0, 2**63 - 1)
    count = number(data.get('limit', 30), 1, 160)
    rows, more = log.page(name, after, count)
    return {'entries': rows, 'after': rows[-1]['step'] if rows else after, 'more': more}
