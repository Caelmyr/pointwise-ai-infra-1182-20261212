from fractions import Fraction

from ..orders.api import cut_named
from ..plates.api import stock
from ..plates.contracts import read_as
from ..seats.api import live
from ..seats.contracts import admits
from ..survey.api import certificate
from ..survey.contracts import native_at
from ..values import Refusal, label, record
from .rules import Inspection


def violations(log, glass, plate, row):
    body = row['body']
    request = body['request']
    previous = live(log, glass, row['step'])
    actual = previous['body']
    faults = []
    if body['opening'] != previous['step'] or body['certificate'] != actual['certificate']:
        faults.append('installation')
    if body['seal'] != plate['seal'] or body['plate'] != plate['edition']:
        faults.append('physical-guide')
    try:
        decoded = read_as(bytes.fromhex(body['payload']), request['reader'])
    except (Refusal, ValueError):
        return faults + ['unreadable']
    if decoded != body['readback'] or decoded['shape'] != plate['shape']:
        faults.append('decoder')
    calibrated = certificate(log, glass, actual['certificate'])['body']
    order = cut_named(log, glass, request['order'])
    desired = native_at(calibrated, order['mark'])
    observed = Fraction(decoded['native'])
    if desired != observed:
        faults.append('position')
    if not admits(actual, observed) or not admits(actual, desired):
        faults.append('aperture')
    return faults


def audit(log, data):
    record(data, ('glass',))
    glass = label(data['glass'])
    plate = stock(log, glass)['body']
    rows = log.series(glass, 'pick')
    errors = []
    for row in rows:
        messages = violations(log, glass, plate, row)
        if messages:
            errors.append({'token': row['name'], 'step': row['step'], 'issues': messages})
    return {'plate': plate['edition'], 'inspected': len(rows), 'valid': not errors, 'errors': errors}


def scan(log, data):
    selection = Inspection(data)
    rows = log.series(selection.glass, 'pick')
    found = []
    for row in rows:
        body = row['body']
        decoded = read_as(bytes.fromhex(body['payload']), 'shared')
        if selection.includes(row['step'], decoded['native']):
            found.append({'step': row['step'], 'token': row['name'], 'native': decoded['native'],
                          'shape': decoded['shape']})
    return {'receipt-count': len(found), 'impressions': found}
