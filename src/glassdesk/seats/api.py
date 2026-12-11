from ..orders.api import catalog
from ..survey.api import certificate
from ..values import Refusal, label, missing, number, record
from .contracts import Opening


def live(log, glass, when=None):
    row = log.tail(glass, 'seat', when)
    if row is None:
        raise missing('installed camera seat')
    return row


def install(log, data):
    opening = Opening.parse(data)
    glass = label(data['glass'])
    catalog(log, glass)
    evidence = certificate(log, glass, opening.certificate)
    if evidence['body']['seat'] != opening.seat:
        raise Refusal('seat-evidence', 'certificate belongs to another seat')
    prior = log.tail(glass, 'seat')
    if prior is not None and prior['body'] == opening.view():
        return prior
    active = prior['body']['certificate'] if prior else None
    if active != opening.previous:
        raise Refusal('seat-moved', 'camera was moved since this request was prepared')
    if log.one(glass, 'seat', opening.certificate) is not None:
        raise Refusal('seat-reused', 'reinstallation needs a fresh certificate')
    return log.add(glass, 'seat', opening.certificate, opening.view())


def status(log, data):
    record(data, ('glass',), ('step',))
    glass = label(data['glass'])
    when = number(data['step'], 0, 2**63 - 1) if 'step' in data else None
    return live(log, glass, when)


def seat_history(log, data):
    record(data, ('glass',))
    glass = label(data['glass'])
    catalog(log, glass)
    return {'openings': log.series(glass, 'seat')}
