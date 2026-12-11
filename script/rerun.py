#!/usr/bin/env python3
"""End-to-end rerun of the tilted-camera repair chain.

Part 1 drives the real ``python -m glassdesk`` CLI subprocess against the
sweep examples; part 2 drives the real HTTP listener against the manual bench
examples.  Every request and every response (refusals included) is written to
the transcript under run-logs/ and printed with stable section headers.

The example files are untrusted input and are only read as JSON paths; the
script itself lives outside their directory.
"""

import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'src'
EXAMPLES = ROOT / 'examples'
ENV = {**os.environ, 'PYTHONPATH': str(SRC), 'PYTHONDONTWRITEBYTECODE': '1'}


def load(name):
    return json.loads((EXAMPLES / name).read_text())


class Transcript:
    def __init__(self, path):
        self.path = path
        self.lines = []

    def section(self, title):
        banner = f'\n===== {title} ====='
        self.lines.append(banner)
        print(banner)

    def add(self, label, payload):
        text = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        entry = f'{label}: {text}'
        self.lines.append(entry)
        print(entry)

    def save(self):
        self.path.write_text('\n'.join(self.lines) + '\n')


class CliDesk:
    def __init__(self, logfile):
        self.logfile = logfile

    def call(self, command, payload, expect_error=False):
        request = json.dumps(payload)
        startup = f"import sys; sys.path.insert(0, {str(SRC)!r}); " \
                  f"from glassdesk.__main__ import main; sys.exit(main())"
        proc = subprocess.run(
            [sys.executable, '-I', '-c', startup, '--log', str(self.logfile),
             'call', command, request],
            cwd=ROOT, capture_output=True, text=True, env=ENV, timeout=20)
        if expect_error:
            assert proc.returncode == 1, proc.stdout
            return json.loads(proc.stderr)
        assert proc.returncode == 0, proc.stderr
        return json.loads(proc.stdout)


class HttpDesk:
    def __init__(self, logfile, port=24061):
        startup = f"import sys; sys.path.insert(0, {str(SRC)!r}); " \
                  f"from glassdesk.__main__ import main; main()"
        self.proc = subprocess.Popen(
            [sys.executable, '-I', '-c', startup, '--log', str(logfile),
             'serve', '--host', '127.0.0.1', '--port', str(port)],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=ENV)
        self.base = f'http://127.0.0.1:{port}'
        for _ in range(100):
            try:
                with urllib.request.urlopen(self.base + '/healthz', timeout=2) as reply:
                    if json.load(reply)['ready']:
                        break
            except OSError:
                time.sleep(0.1)
        else:
            raise RuntimeError('listener did not become ready')

    def post(self, command, payload, expect_error=False):
        request = urllib.request.Request(
            self.base + '/work/' + command,
            data=json.dumps(payload).encode(),
            headers={'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(request, timeout=5) as reply:
                body = json.load(reply)
                assert not expect_error
                return body
        except urllib.error.HTTPError as exc:
            assert expect_error and exc.code == 409, exc.read()
            return json.loads(exc.read())

    def close(self):
        self.proc.terminate()
        self.proc.wait(timeout=10)


def cli_sweep_chain(log, report):
    desk = CliDesk(log)
    glass = 'review'
    base = {'glass': glass}
    report.section('PART 1 - CLI: tilted sweeps, diagnose, calibrate, release, pick')

    report.add('book register.json', desk.call('book', load('register.json')))

    sweeps = load('tilted-sweeps.json')
    original = sweeps[0]
    for index, sweep in enumerate(sweeps):
        report.add(f'sweep #{index + 1} {sweep["seat"]}/{sweep["pass"]}',
                   desk.call('sweep', sweep))
    # equivalent retransmission of the first complete sweep: same identity, no new pass
    report.add('sweep equivalent replay (same pass, same values)',
               desk.call('sweep', original))
    report.add('passes for seat first', desk.call('passes', {**base, 'seat': 'first'}))

    for seat in ('first', 'second', 'distorted'):
        report.add(f'diagnose seat {seat}', desk.call('diagnose', {**base, 'seat': seat}))
    report.add('calibrate distorted (must refuse)',
               desk.call('calibrate', {**base, 'seat': 'distorted', 'certificate': 'x'},
                         expect_error=True))
    report.add('calibrate first -> certificate a',
               desk.call('calibrate', {**base, 'seat': 'first', 'certificate': 'a'}))
    report.add('calibrate second -> certificate b',
               desk.call('calibrate', {**base, 'seat': 'second', 'certificate': 'b'}))
    report.add('calibrate first replay (idempotent)',
               desk.call('calibrate', {**base, 'seat': 'first', 'certificate': 'a'}))
    report.add('reading certificate a at ordered mark 5',
               desk.call('reading', {**base, 'certificate': 'a', 'mark': 5}))

    openings = load('openings.json')
    report.add('install first opening (openings.json #1)', desk.call('install', openings[0]))
    report.add('release automatic plot plate', desk.call('release', {**base, 'edition': 'auto'}))
    report.add('plate layout (coverage of every registered cut)',
               desk.call('plate-layout', base))

    edge_request = {**base, 'order': 'edge', 'reader': 'plotter', 'token': 'edge-token'}
    edge = desk.call('pick', edge_request)
    report.add('pick edge on first seat', edge)
    report.add('media edge decoded with shared reader',
               desk.call('media', {**base, 'token': 'edge-token', 'reader': 'shared'}))

    report.add('reinstall second seat (openings.json #2)', desk.call('install', openings[1]))
    report.add('active opening after reinstall', desk.call('active', base))
    report.add('replay original edge pickup with original token',
               desk.call('pick', edge_request))
    report.add('picked list (replay must not add a row)', desk.call('picked', base))

    for order, token in (('body', 'body-token'), ('middle', 'middle-token')):
        report.add(f'pick {order} through the second seat',
                   desk.call('pick', {**base, 'order': order, 'reader': 'plotter',
                                      'token': token}))
    report.add('pick end through the second seat (outside window, must refuse)',
               desk.call('pick', {**base, 'order': 'end', 'reader': 'plotter',
                                  'token': 'end-token'}, expect_error=True))
    report.add('receipt lookup for refused end token (must be missing)',
               desk.call('receipt', {**base, 'token': 'end-token'}, expect_error=True))
    report.add('packing after refusals', desk.call('packing', base))
    report.add('stock-residual at current seat', desk.call('stock-residual', base))
    report.add('audit of every physical take', desk.call('audit', base))
    report.add('seat-history', desk.call('seat-history', base))


def http_bench_chain(log, report):
    desk = HttpDesk(log)
    try:
        glass = 'review-bench'
        base = {'glass': glass}
        report.section('PART 2 - HTTP: manual bench witnesses, reseat, middle vs outer piece')

        register = {**load('register.json'), 'glass': glass}
        report.add('POST /work/book', desk.post('book', register))
        for entry in load('bench.json'):
            report.add(f'POST /work/bench seat {entry["seat"]}',
                       desk.post('bench', {**entry, 'glass': glass}))

        openings = load('openings.json')
        first = {**openings[0], 'glass': glass}
        second = {**openings[1], 'glass': glass}
        report.add('POST /work/install first opening', desk.post('install', first))
        report.add('POST /work/release automatic plot plate',
                   desk.post('release', {**base, 'edition': 'bench-auto'}))
        edge_request = {**base, 'order': 'edge', 'reader': 'plotter', 'token': 'bench-edge'}
        report.add('POST /work/pick edge on first seat', desk.post('pick', edge_request))

        report.add('POST /work/install second seat', desk.post('install', second))
        report.add('replay edge pickup with the original token',
                   desk.post('pick', edge_request))
        middle = desk.post('pick', {**base, 'order': 'middle', 'reader': 'plotter',
                                    'token': 'bench-middle'})
        report.add('pick middle (between engraved lines) on second seat', middle)
        report.add('pick end (outer piece) on second seat, must refuse',
                   desk.post('pick', {**base, 'order': 'end', 'reader': 'plotter',
                                      'token': 'bench-end'}, expect_error=True))
        report.add('media middle with shared reader',
                   desk.post('media', {**base, 'token': 'bench-middle', 'reader': 'shared'}))
        report.add('media middle with jig reader (plot plate, must refuse reader)',
                   desk.post('media', {**base, 'token': 'bench-middle', 'reader': 'jig'},
                             expect_error=True))
        report.add('packing', desk.post('packing', base))
        report.add('audit (pickup responsibility)', desk.post('audit', base))
        report.add('diagnostic coverage still queryable on a sweep seat name',
                   desk.post('coverage', {**base, 'seat': 'first'}))
    finally:
        desk.close()


def main():
    with tempfile.TemporaryDirectory(prefix='glassdesk-rerun-') as scratch:
        scratch = Path(scratch)
        report = Transcript(ROOT / 'run-logs' / 'rerun-transcript.jsonl')
        cli_sweep_chain(scratch / 'sweeps.sqlite', report)
        http_bench_chain(scratch / 'bench.sqlite', report)
        report.save()
        print(f'\ntranscript written to {report.path}')


if __name__ == '__main__':
    main()
