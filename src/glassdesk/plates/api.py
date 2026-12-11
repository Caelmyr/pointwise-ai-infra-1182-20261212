import hashlib

from ..orders.api import catalog
from ..seats.api import live
from ..survey.api import certificate
from ..values import Refusal, label, missing, record, wire
from .contracts import press_values


def make(log, glass, edition, shape):
    order = catalog(log, glass)
    past = log.tail(glass, 'plate')
    if past is not None:
        if (past['name'], past['body']['shape']) != (edition, shape):
            raise Refusal('one-plate', 'this glass already has a physical guide')
        return past
    mounting = live(log, glass)
    proof = certificate(log, glass, mounting['body']['certificate'])
    allowed = {}
    for cut in order['cuts']:
        if shape == 'plot' or cut['mark'] in order['anchors']:
            allowed[cut['name']] = {'mark': cut['mark'], 'native': proof['body']['positions'][cut['mark']]}
    if not allowed:
        raise Refusal('no-stock', 'none of the ordered impressions are supported by this plate')
    panel = {'edition': edition, 'shape': shape, 'mounted_at': mounting['step'], 'cuts': allowed}
    panel['seal'] = hashlib.sha256(wire(panel).encode()).hexdigest()
    return log.add(glass, 'plate', edition, panel)


def manual(log, data):
    return make(log, *press_values(data))


def release(log, data):
    record(data, ('glass', 'edition'))
    return make(log, label(data['glass']), label(data['edition']), 'plot')


def stock(log, glass):
    past = log.tail(glass, 'plate')
    if past is None:
        raise missing('physical plate')
    return past


def mounted(log, data):
    record(data, ('glass',))
    return stock(log, label(data['glass']))
