from fractions import Fraction

from ..orders.api import catalog
from ..values import label, record
from .api import drives, matrix


def coverage(log, data):
    record(data, ('glass', 'seat'))
    glass, seat = label(data['glass']), label(data['seat'])
    anchors = catalog(log, glass)['anchors']
    rows = drives(log, glass, seat)
    slots = matrix(rows, anchors)
    read_count = sum(len(row['readings']) for row in slots)
    vacancies = [row['mark'] for row in slots if len(row['readings']) == 0]
    disagreed = [row['mark'] for row in slots if len({item['at'] for item in row['readings']}) > 1]
    return {'passes': len(rows), 'readings': read_count, 'missing': vacancies, 'disagreed': disagreed}


def repeatability(log, data):
    record(data, ('glass', 'seat'))
    glass, seat = label(data['glass']), label(data['seat'])
    anchors = catalog(log, glass)['anchors']
    result = []
    for row in matrix(drives(log, glass, seat), anchors):
        found = [Fraction(sample['at']) for sample in row['readings']]
        extent = str(max(found) - min(found)) if len(found) > 1 else None
        result.append({'mark': row['mark'], 'support': len(found), 'extent': extent})
    return {'seat': seat, 'repeatability': result}


def correspond(log, data):
    from ..values import missing

    record(data, ('glass', 'seat', 'left', 'right'))
    glass, seat = label(data['glass']), label(data['seat'])
    left, right = label(data['left']), label(data['right'])
    plan = catalog(log, glass)
    by_id = {entry['body']['pass']: entry['body']['samples'] for entry in drives(log, glass, seat)}
    if left not in by_id or right not in by_id:
        raise missing('identified pass pair')
    comparisons = []
    for mark in plan['anchors']:
        p, q = by_id[left].get(mark), by_id[right].get(mark)
        gap = str(Fraction(q) - Fraction(p)) if p is not None and q is not None else None
        comparisons.append({'mark': mark, 'left': p, 'right': q, 'difference': gap})
    return {'seat': seat, 'left': left, 'right': right, 'comparison': comparisons}


def occlusions(log, data):
    from ..values import missing

    record(data, ('glass', 'seat', 'pass'))
    glass, seat = label(data['glass']), label(data['seat'])
    pass_id = label(data['pass'])
    anchors = catalog(log, glass)['anchors']
    for entry in drives(log, glass, seat):
        if entry['body']['pass'] == pass_id:
            samples = entry['body']['samples']
            break
    else:
        raise missing('sweep pass')
    gaps = []
    run = []
    for mark in anchors:
        if samples.get(mark) is None:
            state = 'masked' if mark in samples else 'absent'
            run.append({'mark': mark, 'state': state})
        elif run:
            gaps.append(run)
            run = []
    if run:
        gaps.append(run)
    return {'seat': seat, 'pass': pass_id, 'gap-runs': gaps}


def paired_extent(log, data):
    comparisons = correspond(log, data)
    shifts = [(entry['mark'], Fraction(entry['difference'])) for entry in comparisons['comparison']
              if entry['difference'] is not None]
    if not shifts:
        return {'paired': 0, 'extent': None, 'extrema': []}
    low = min(value for _, value in shifts)
    high = max(value for _, value in shifts)
    extrema = [mark for mark, value in shifts if value in (low, high)]
    return {'paired': len(shifts), 'extent': [str(low), str(high)], 'extrema': extrema}


def complete_map(log, data):
    from .api import verified_passes

    record(data, ('glass', 'seat'))
    glass, seat = label(data['glass']), label(data['seat'])
    plan = catalog(log, glass)
    rows = drives(log, glass, seat)
    complete = {row['name'] for row in verified_passes(rows, plan['anchors'])}
    verdicts = []
    for row in rows:
        samples = row['body']['samples']
        usable = sum(samples.get(mark) is not None for mark in plan['anchors'])
        verdicts.append({'pass': row['body']['pass'], 'complete': row['name'] in complete,
                         'usable': usable, 'unseen': len(plan['anchors'])-usable})
    return {'seat': seat, 'pass-map': verdicts}
