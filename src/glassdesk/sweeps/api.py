from fractions import Fraction

from ..orders.api import catalog
from ..values import Refusal, label, measure, missing, record
from .rules import Sweep


def drives(log, glass, seat):
    return [row for row in log.series(glass, 'sweep') if row['body']['seat'] == seat]


def upload(log, data):
    record(data, ('glass', 'seat', 'pass', 'samples'))
    glass = label(data['glass'])
    anchors = catalog(log, glass)['anchors']
    sweep = Sweep.parse(data, anchors)
    socket = f'{sweep.seat}:{sweep.pass_id}'
    previous = log.one(glass, 'sweep', socket)
    if previous is None and len(drives(log, glass, sweep.seat)) >= 16:
        raise Refusal('passes-full', 'this camera seat already holds sixteen passes')
    return log.add(glass, 'sweep', socket, sweep.view())


def passes(log, data):
    record(data, ('glass', 'seat'))
    glass, seat = label(data['glass']), label(data['seat'])
    catalog(log, glass)
    return {'glass': glass, 'seat': seat, 'passes': drives(log, glass, seat)}


def matrix(rows, anchors):
    output = []
    for target in anchors:
        supported = []
        for row in rows:
            reader = row['body']
            value = reader['samples'].get(target)
            if value is not None:
                supported.append({'pass': reader['pass'], 'at': value})
        output.append({'mark': target, 'readings': supported})
    return output


def witnesses(log, data):
    record(data, ('glass', 'seat'), ('mark',))
    glass, seat = label(data['glass']), label(data['seat'])
    anchors = catalog(log, glass)['anchors']
    if 'mark' in data:
        target = str(measure(data['mark']))
        if target not in anchors:
            raise missing('anchor')
        anchors = [target]
    return {'seat': seat, 'anchors': matrix(drives(log, glass, seat), anchors)}


def verified_passes(rows, anchors):
    return [row for row in rows if all(row['body']['samples'].get(mark) is not None for mark in anchors)]


def normalize(row, anchors):
    return [Fraction(row['body']['samples'][target]) for target in anchors]
