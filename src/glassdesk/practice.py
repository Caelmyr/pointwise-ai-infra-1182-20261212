from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from .desk import Desk


def order(glass, anchors=range(0, 10, 2)):
    return {'glass': glass, 'title': 'East hall display glass', 'anchors': list(anchors), 'cuts': [
        {'name': 'edge', 'mark': 2, 'caption': 'trial edge'},
        {'name': 'body', 'mark': 4, 'caption': 'body impression'},
        {'name': 'middle', 'mark': 5, 'caption': 'middle impression'},
        {'name': 'end', 'mark': 7, 'caption': 'outer impression'},
    ]}


def load(desk, glass, passes, name='straight'):
    desk.run('book', order(glass))
    for pass_id, marks in passes:
        desk.run('sweep', {'glass': glass, 'seat': name, 'pass': pass_id,
                           'samples': [{'mark': x, 'native': 3*x-1} for x in marks]})


def actions(desk, glass):
    shared = {'glass': glass}
    certificate = desk.run('calibrate', {**shared, 'seat': 'straight', 'certificate': 'opening'})
    desk.run('install', {**shared, 'seat': 'straight', 'certificate': 'opening', 'previous': None,
                         'low': 1, 'high': 22})
    desk.run('release', {**shared, 'edition': 'first'})
    out = desk.run('pick', {**shared, 'order': 'middle', 'reader': 'plotter', 'token': 'demonstration'})
    return {'certificate': certificate, 'receipt': out, 'final': desk.run('audit', shared)}


def demo(path):
    with TemporaryDirectory() as directory:
        desk = Desk(str(Path(directory) / 'demo.sqlite') if path == ':memory:' else path)
        load(desk, 'commission', [(name, range(0, 10, 2)) for name in ('up', 'down')])
        return actions(desk, 'commission')


def fault_replay(count, seed, *, directory=None):
    import random

    sampler = random.Random(seed)
    with TemporaryDirectory(dir=directory) as scratch:
        desk = Desk(str(Path(scratch) / 'replay.sqlite'))
        load(desk, 'steady', [(name, range(0, 10, 2)) for name in ('p1', 'p2')])
        expected = desk.run('diagnose', {'glass': 'steady', 'seat': 'straight'})
        for trial in range(count):
            first = list(range(0, 10, 2))
            second = first.copy()
            sampler.shuffle(first)
            sampler.shuffle(second)
            glass = f'cut-{trial}'
            passes = [('p1', first), ('p2', second), ('p1', reversed(first))]
            load(desk, glass, passes)
            result = desk.run('diagnose', {'glass': glass, 'seat': 'straight'})
            if {**result, 'glass': 'steady'} != expected:
                raise RuntimeError('reordered repeats changed the diagnosis')
    return {'replays': count, 'matches': count, 'seed': seed, 'status': expected['status']}


def bench(count):
    import tracemalloc

    with TemporaryDirectory() as directory:
        desk = Desk(str(Path(directory) / 'timing.sqlite'))
        tracemalloc.start()
        started = perf_counter()
        try:
            for index in range(count):
                load(desk, f'panel-{index}', [(name, range(0, 10, 2)) for name in ('a', 'b')])
                if not actions(desk, f'panel-{index}')['final']['valid']:
                    raise RuntimeError('commissioning output did not pass audit')
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
    elapsed = perf_counter()-started
    return {'glasses': count, 'elapsed_ms': round(elapsed*1000, 3),
            'rate': int(count/elapsed), 'peak_bytes': peak}
