from fractions import Fraction

from ..values import label, measure, record
from .api import catalog


def division(log, data):
    record(data, ('glass', 'mark'))
    mark = measure(data['mark'])
    anchors = tuple(map(Fraction, catalog(log, label(data['glass']))['anchors']))
    left = max((x for x in anchors if x <= mark), default=None)
    right = min((x for x in anchors if x >= mark), default=None)
    return {'mark': str(mark), 'left': str(left) if left is not None else None,
            'right': str(right) if right is not None else None, 'anchored': left == mark == right}


def workload(log, data):
    record(data, ('glass',))
    glass = catalog(log, label(data['glass']))
    locations = {}
    for cut in glass['cuts']:
        locations.setdefault(cut['mark'], []).append(cut['name'])
    return {'orders': len(glass['cuts']), 'locations': len(locations),
            'crowded': [names for names in locations.values() if len(names) > 1]}


def register_turns(anchors, cuts):
    ordered = sorted(cuts, key=lambda row: (Fraction(row['mark']), row['name']))
    lanes = []
    for index, (left, right) in enumerate(zip(anchors, anchors[1:])):
        start, stop = Fraction(left), Fraction(right)
        last = index == len(anchors)-2
        selected = []
        for cut in ordered:
            p = Fraction(cut['mark'])
            if start <= p < stop or last and p == stop:
                selected.append(cut['name'])
        lanes.append({'left': left, 'right': right, 'include-right': last, 'orders': selected})
    return lanes


def runs(log, data):
    record(data, ('glass',), ('empty',))
    from ..values import invalid

    include_empty = data.get('empty', True)
    if type(include_empty) is not bool:
        raise invalid('empty selector must be true or false')
    glass = label(data['glass'])
    plan = catalog(log, glass)
    lanes = register_turns(plan['anchors'], plan['cuts'])
    return {'glass': glass, 'traverses': lanes if include_empty else [item for item in lanes if item['orders']]}


def gaps(log, data):
    record(data, ('glass',))
    markbook = catalog(log, label(data['glass']))
    anchors = markbook['anchors']
    intervals = []
    by_anchor = {}
    for lane in register_turns(anchors, markbook['cuts']):
        width = Fraction(lane['right']) - Fraction(lane['left'])
        intervals.append({'left': lane['left'], 'right': lane['right'], 'width': str(width),
                          'impressions': len(lane['orders'])})
        by_anchor[lane['left']] = width
    narrow = min(by_anchor.values())
    wide = max(by_anchor.values())
    return {'intervals': intervals, 'tightest': str(narrow), 'widest': str(wide),
            'at-tightest': [key for key, size in by_anchor.items() if size == narrow]}


def amendments(log, data):
    record(data, ('glass',), ('mark',))
    glass = label(data['glass'])
    plan = catalog(log, glass)
    anchor_set = set(plan['anchors'])
    target = str(measure(data['mark'])) if 'mark' in data else None
    result = []
    groups = {}
    for cut in plan['cuts']:
        point = cut['mark']
        if target is None or point == target:
            groups.setdefault(point, []).append({'order': cut['name'], 'caption': cut['caption']})
    for point in sorted(groups, key=Fraction):
        result.append({'mark': point, 'engraved': point in anchor_set, 'impressions': groups[point]})
    return {'glass': glass, 'locations': result}
