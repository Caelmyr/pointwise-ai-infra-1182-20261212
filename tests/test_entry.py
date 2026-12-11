from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Thread
from urllib.request import Request, urlopen

from glassdesk.__main__ import main
from glassdesk.http import GlassListener
from glassdesk.practice import fault_replay, order
from tests import Workshop


class TestEntry(Workshop):
    def setUp(self):
        self.use_file()

    def invoke(self, *arguments):
        project = Path(__file__).resolve().parents[1]
        command = [sys.executable, '-m', 'glassdesk', '--log', self.file, *arguments]
        environment = dict(os.environ, PYTHONPATH=str(project / 'src'), PYTHONDONTWRITEBYTECODE='1')
        return subprocess.run(command, cwd=project, capture_output=True, timeout=6, text=True, env=environment)

    def test_cli_commissions_and_a_separate_process_reads_the_durable_receipt(self):
        console = StringIO()
        with redirect_stdout(console):
            commissioning = main(['--log', self.file, 'demo'])
        self.assertEqual(0, commissioning)
        built = json.loads(console.getvalue())
        self.assertTrue(built['final']['valid'])
        self.assertEqual('14', built['receipt']['body']['readback']['native'])
        lookup = self.invoke('call', 'receipt', '{"glass":"commission","token":"demonstration"}')
        self.assertEqual(0, lookup.returncode, lookup.stderr)
        self.assertEqual(built['receipt'], json.loads(lookup.stdout))

    def test_http_reads_and_writes_the_same_file_as_the_cli_desk(self):
        with GlassListener(self.file, '127.0.0.1', 0) as server:
            thread = Thread(target=server.serve_forever, kwargs={'poll_interval': .01})
            thread.start()
            try:
                base = f'http://127.0.0.1:{server.server_port}'
                with urlopen(base + '/healthz', timeout=2) as response:
                    self.assertEqual({'ready': True}, json.load(response))
                headers = {'Content-Type': 'application/json'}
                data = json.dumps(order('hall')).encode()
                request = Request(base + '/work/book', data, headers)
                with urlopen(request, timeout=2) as response:
                    inserted = json.load(response)
                console = StringIO()
                with redirect_stdout(console):
                    direct = main(['--log', self.file, 'call', 'manifest', '{"glass":"hall"}'])
                self.assertEqual(0, direct)
                self.assertEqual(inserted['body']['cuts'], json.loads(console.getvalue())['cuts'])
            finally:
                server.shutdown()
                thread.join(1)

    def test_fault_replay_random_orders_preserve_current_diagnosis(self):
        result = fault_replay(3, 905, directory=Path(self.file).parent)
        self.assertEqual({'replays': 3, 'matches': 3, 'seed': 905, 'status': 'sound'}, result)

    def test_simultaneous_retries_commit_one_irreversible_pickup(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        self.mounted()
        wait = Barrier(2)

        def receive():
            wait.wait(2)
            return self.pick()

        with ThreadPoolExecutor(max_workers=2) as pool:
            a = pool.submit(receive)
            b = pool.submit(receive)
            self.assertEqual(a.result(timeout=3), b.result(timeout=3))
        self.assertEqual(1, self.run_at('packing')['sent'])
        self.assertEqual(['body', 'end', 'middle'], self.run_at('packing')['remaining'])
        self.assertTrue(self.run_at('audit')['valid'])
