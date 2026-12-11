from tests import Workshop


FIRST = ['0', '10', '120/7', '45/2', '80/3']
SECOND = ['5', '18', '80/3', '230/7', '75/2']
BENCH_FIRST = [('0', '0'), ('2', '10'), ('4', '120/7'), ('5', '20'),
               ('6', '45/2'), ('7', '420/17'), ('8', '80/3')]
BENCH_SECOND = [('0', '5'), ('2', '18'), ('4', '80/3'), ('5', '30'),
                ('6', '230/7'), ('7', '106/3'), ('8', '75/2')]
MARKS = (0, 2, 4, 6, 8)


class TestReseatDelivery(Workshop):
    def setUp(self):
        super().setUp()
        self.registered()

    def sweep_certificates(self):
        for seat, readings in (('first', FIRST), ('second', SECOND)):
            for pass_id in ('out', 'back'):
                self.run_at('sweep', seat=seat, **{'pass': pass_id},
                            samples=[{'mark': x, 'native': y} for x, y in zip(MARKS, readings)])
        self.run_at('calibrate', seat='first', certificate='a')
        self.run_at('calibrate', seat='second', certificate='b')

    def bench_certificates(self):
        for seat, stamp, register in (('first', 'a', BENCH_FIRST), ('second', 'b', BENCH_SECOND)):
            self.run_at('bench', seat=seat, certificate=stamp,
                        positions=[{'mark': int(x), 'native': y} for x, y in register])

    def mount(self, certificate='a', low=0, high=36):
        previous = None if certificate == 'a' else 'a'
        return self.install(seat='first' if certificate == 'a' else 'second',
                            stamp=certificate, previous=previous, low=low, high=high)

    def test_automatic_plot_plate_remaps_native_coordinates_after_reseat(self):
        self.sweep_certificates()
        self.mount()
        plate = self.run_at('release', edition='auto')
        self.assertEqual('plot', plate['body']['shape'])
        edge = self.pick(order='edge', token='edge-1', reader='plotter')
        self.assertEqual('10', edge['body']['readback']['native'])

        # legal reinstallation at the second seat with its narrower window
        self.mount('b', low=16, high=34)
        # the original request replays to the identical receipt, no second take
        self.assertEqual(edge, self.pick(order='edge', token='edge-1', reader='plotter'))
        self.assertEqual(1, len(self.run_at('picked')['takes']))

        # the physical plate keeps glass marks; the new seat supplies coordinates
        middle = self.pick(order='middle', token='mid', reader='shared')
        self.assertEqual('30', middle['body']['readback']['native'])
        self.assertEqual('b', middle['body']['certificate'])
        body = self.pick(order='body', token='body', reader='plotter')
        self.assertEqual('80/3', body['body']['readback']['native'])

    def test_window_refusal_consumes_no_order_and_writes_no_receipt(self):
        self.sweep_certificates()
        self.mount()
        self.run_at('release', edition='auto')
        self.pick(order='edge', token='edge-1', reader='plotter')
        self.mount('b', low=16, high=34)
        # the outer cut projects to 106/3 > 34: it cannot leave the bench
        self.rejected('aperture', 'pick', order='end', token='outer', reader='plotter')
        self.rejected('missing', 'receipt', token='outer')
        self.assertIn('end', self.run_at('packing')['remaining'])
        residual = self.run_at('stock-residual')
        self.assertEqual([{'order': 'body', 'predicted-native': '80/3'},
                          {'order': 'middle', 'predicted-native': '30'}], residual['ready'])
        self.assertEqual([{'order': 'end', 'predicted-native': '106/3'}], residual['out-of-window'])
        # the same order can be picked once the seat evidence would admit it
        self.assertTrue(self.run_at('audit')['valid'])

    def test_manual_bench_witnesses_reproduce_the_reseat_chain(self):
        self.bench_certificates()
        self.mount()
        self.run_at('release', edition='bench-plot')
        self.pick(order='edge', token='edge-1', reader='plotter')
        self.mount('b', low=16, high=34)
        # between-engraving middle piece: delivered through the second seat
        middle = self.pick(order='middle', token='mid', reader='plotter')
        self.assertEqual('30', middle['body']['readback']['native'])
        # outer piece: the current window cannot pass it, with no pickup record
        self.rejected('aperture', 'pick', order='end', token='outer', reader='plotter')
        self.assertEqual(['edge-1', 'mid'], [row['name'] for row in self.run_at('picked')['takes']])
        media = self.run_at('media', token='mid', reader='shared')
        self.assertEqual({'shape': 'plot', 'native': '30', 'reader': 'shared'}, media['impression'])
        self.assertEqual(20, media['bytes'])
        audit = self.run_at('audit')
        self.assertTrue(audit['valid'])
        self.assertEqual(2, audit['inspected'])

    def test_manual_pin_plate_still_serves_only_engraved_orders(self):
        self.bench_certificates()
        self.mount()
        self.run_at('press', shape='pin', edition='manual-pin')
        layout = self.run_at('plate-layout')['stations']
        self.assertEqual([True, True, False, False], [row['covered'] for row in layout])
        edge = self.pick(order='edge', token='pin-edge', reader='jig')
        self.assertEqual('PIN1', bytes.fromhex(edge['body']['payload'])[:4].decode())
        self.rejected('unsupported-cut', 'pick', order='middle', token='m', reader='jig')
        self.rejected('reader', 'pick', order='body', token='bod', reader='plotter')
