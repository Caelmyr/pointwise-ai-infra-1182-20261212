from fractions import Fraction

from ..orders.api import catalog
from ..sweeps.api import drives, normalize, verified_passes
from ..values import Refusal, label, missing, record
from .contracts import Bench, ProjectiveScale, stations


def diagnose(anchors, rows, marks):
    complete = verified_passes(rows, list(map(str, anchors)))
    support = [row['body']['pass'] for row in complete]
    report = {'support': support, 'source': 'sweeps'}
    if len(complete) < 2:
        return {**report, 'status': 'need-passes'}
    normalized = [normalize(row, list(map(str, anchors))) for row in complete]
    first = normalized[0]
    if any(first != row for row in normalized[1:]):
        return {**report, 'status': 'disagreement'}
    guide = ProjectiveScale.fit(anchors, first)
    if guide is None or not guide.valid(anchors, first):
        return {**report, 'status': 'off-scale'}
    positions = {str(x): str(guide.at(x)) for x in marks}
    model = {'kind': 'affine' if guide.c == 0 else 'perspective',
             'a': str(guide.a), 'b': str(guide.b), 'c': str(guide.c),
             'pole': None if guide.pole is None else str(guide.pole)}
    return {**report, 'status': 'sound', 'positions': positions, 'points': list(map(str, first)),
            'projection': model}


def inspect(log, data):
    record(data, ('glass', 'seat'))
    glass, seat = label(data['glass']), label(data['seat'])
    plan = catalog(log, glass)
    anchors = tuple(map(Fraction, plan['anchors']))
    return {'glass': glass, 'seat': seat, **diagnose(anchors, drives(log, glass, seat), stations(plan))}


def certify(log, data):
    record(data, ('glass', 'seat', 'certificate'))
    glass, seat = label(data['glass']), label(data['seat'])
    name = label(data['certificate'])
    previous = log.one(glass, 'calibrate', name)
    if previous is not None:
        if previous['body']['seat'] != seat:
            raise Refusal('conflict', 'certificate belongs to another camera seat')
        return previous
    report = inspect(log, {'glass': glass, 'seat': seat})
    if report['status'] != 'sound':
        raise Refusal('unverified', 'camera sweeps did not support a guide: ' + report['status'])
    guide = {key: value for key, value in report.items() if key not in ('glass', 'status')}
    return log.add(glass, 'calibrate', name, {'certificate': name, **guide})


def bench(log, data):
    record(data, ('glass', 'seat', 'certificate', 'positions'))
    glass = label(data['glass'])
    sheet = Bench.parse(data, catalog(log, glass))
    return log.add(glass, 'calibrate', sheet.certificate, sheet.view())


def certificate(log, glass, name):
    found = log.one(glass, 'calibrate', name)
    if found is None:
        raise missing('calibration certificate')
    return found
