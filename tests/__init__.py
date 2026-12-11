import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from glassdesk.desk import Desk
from glassdesk.journal import Journal
from glassdesk.practice import order
from glassdesk.values import Refusal


class Workshop(TestCase):
    def setUp(self):
        log = self.enterContext(Journal(':memory:'))
        self.desk = Desk(':memory:', journal=log)

    def use_file(self):
        shared = Path('/dev/shm')
        test_volume = shared if shared.is_dir() and os.access(shared, os.W_OK) else None
        directory = TemporaryDirectory(dir=test_volume)
        self.addCleanup(directory.cleanup)
        self.file = str(Path(directory.name) / 'workshop.sqlite')
        self.desk = Desk(self.file)

    def run_at(self, name, **data):
        return self.desk.run(name, {'glass': 'hall', **data})

    def registered(self):
        return self.desk.run('book', order('hall'))

    def swept(self, seat='north', pass_id='out', pair=None):
        rows = pair if pair is not None else [(i, i*2+3) for i in range(0, 10, 2)]
        return self.run_at('sweep', seat=seat, **{'pass': pass_id},
                           samples=[{'mark': x, 'native': y} for x, y in rows])

    def bench(self, seat='north', stamp='a', scale=2, offset=3):
        positions = [{'mark': i, 'native': i*scale+offset} for i in (0, 2, 4, 5, 6, 7, 8)]
        return self.run_at('bench', seat=seat, certificate=stamp, positions=positions)

    def install(self, seat='north', stamp='a', previous=None, low=0, high=22):
        return self.run_at('install', seat=seat, certificate=stamp, previous=previous, low=low, high=high)

    def mounted(self, mode='plot', low=0, high=22):
        self.registered()
        self.bench()
        first = self.install(low=low, high=high)
        self.run_at('press', shape=mode, edition='main')
        return first

    def pick(self, order='edge', token='parcel', reader='shared'):
        return self.run_at('pick', order=order, token=token, reader=reader)

    def rejected(self, fault, name, **data):
        with self.assertRaises(Refusal) as raised:
            self.run_at(name, **data)
        self.assertEqual(fault, raised.exception.code)
