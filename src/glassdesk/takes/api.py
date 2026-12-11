from fractions import Fraction

from ..plates.api import stock
from ..plates.contracts import Impression, compatible, read_as
from ..seats.api import live
from ..seats.contracts import admits
from ..survey.api import certificate
from ..survey.contracts import native_at
from ..values import Refusal, label, missing, number, record
from .rules import Ticket


def issuance(log, glass, cut):
    return next((row for row in log.series(glass, 'pick') if row['body']['request']['order'] == cut), None)


def build(log, ticket):
    glass = ticket.glass
    plate = stock(log, glass)
    guide = plate['body']
    if ticket.order not in guide['cuts']:
        raise Refusal('unsupported-cut', 'cut is outside the physical plate coverage')
    shape = guide['shape']
    if not compatible(shape, ticket.reader):
        raise Refusal('reader', 'the reader cannot use this plate')
    # The plate stores glass marks, not fixed bench coordinates: after a legal
    # seat change the same physical impression is addressed through the active
    # seat's own certificate and receiving opening.
    opening = live(log, glass)
    proof = certificate(log, glass, opening['body']['certificate'])
    mark = guide['cuts'][ticket.order]['mark']
    native = native_at(proof['body'], Fraction(mark))
    if not admits(opening['body'], native):
        raise Refusal('aperture', 'intersection is outside the receiving opening')
    payload = Impression(shape, native).press()
    return {'plate': guide['edition'], 'seal': guide['seal'], 'opening': opening['step'],
            'certificate': opening['body']['certificate'], 'payload': payload.hex(),
            'readback': read_as(payload, ticket.reader)}


def prepare(log, data):
    ticket = Ticket.parse(data)
    return {'order': ticket.order, **build(log, ticket)}


def pick(log, data):
    ticket = Ticket.parse(data, True)
    old = log.one(ticket.glass, 'pick', ticket.token)
    if old is not None:
        if old['body']['request'] != ticket.view():
            raise Refusal('token-conflict', 'token belongs to different pickup work')
        return old
    if issuance(log, ticket.glass, ticket.order) is not None:
        raise Refusal('issued', 'that impression has already left the bench')
    return log.add(ticket.glass, 'pick', ticket.token, {'request': ticket.view(), **build(log, ticket)})


def receipt(log, data):
    record(data, ('glass', 'token'))
    found = log.one(label(data['glass']), 'pick', label(data['token']))
    if found is None:
        raise missing('pickup receipt')
    return found


def picked(log, data):
    record(data, ('glass',), ('after', 'limit'))
    glass = label(data['glass'])
    stock(log, glass)
    after = number(data.get('after', 0), 0, 2**63 - 1)
    limit = number(data.get('limit', 32), 1, 96)
    rows = [item for item in log.series(glass, 'pick') if item['step'] > after]
    return {'takes': rows[:limit], 'more': len(rows) > limit}
