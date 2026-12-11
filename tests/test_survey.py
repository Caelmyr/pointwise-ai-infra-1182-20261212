from tests import Workshop


class TestSurvey(Workshop):
    def setUp(self):
        super().setUp()
        self.registered()

    def test_no_observations_and_replayed_one_pass_are_not_supported(self):
        empty = self.run_at('diagnose', seat='north')
        self.assertEqual({'status': 'need-passes', 'support': []},
                         {key: empty[key] for key in ('status', 'support')})
        self.swept()
        self.swept()
        self.assertEqual(['out'], self.run_at('diagnose', seat='north')['support'])
        self.rejected('unverified', 'calibrate', seat='north', certificate='a')
        self.assertEqual([], self.run_at('certificates')['certificates'])

    def test_affine_certificate_and_predictions_preserve_exact_measurements(self):
        pairs = [(0, '1/3'), (2, '4/3'), (4, '7/3'), (6, '10/3'), (8, '13/3')]
        self.swept(pair=pairs)
        self.swept(pass_id='back', pair=reversed(pairs))
        result = self.run_at('calibrate', seat='north', certificate='a')['body']
        self.assertEqual(['out', 'back'], result['support'])
        self.assertEqual('17/6', result['positions']['5'])
        self.assertEqual('23/6', self.run_at('reading', certificate='a', mark=7)['at'])
        self.assertIsNone(self.run_at('reading', certificate='a', mark=9)['at'])
        route = self.run_at('tick-travel', certificate='a', marks=[0, 4, 5, 8])
        self.assertEqual(['2', '1/2', '3/2'], [row['native-gap'] for row in route['ticks']])
        self.assertEqual('4', route['total-travel'])

    def test_constant_and_reversed_observations_never_become_certificates(self):
        for seat, numbers in [('constant', [5]*5), ('reverse', [10, 8, 6, 4, 2])]:
            for key in ('out', 'back'):
                self.swept(seat, key, zip([0, 2, 4, 6, 8], numbers))
            result = self.run_at('diagnose', seat=seat)
            self.assertEqual('off-scale', result['status'])
            self.assertNotIn('positions', result)
        self.assertEqual([], self.run_at('certificates')['certificates'])

    def test_late_complete_conflict_does_not_mutate_sealed_certificate(self):
        self.swept()
        self.swept(pass_id='back')
        sealed = self.run_at('calibrate', seat='north', certificate='a')
        self.swept(pass_id='refit', pair=[(x, 2*x+4) for x in range(0, 10, 2)])
        self.assertEqual('disagreement', self.run_at('diagnose', seat='north')['status'])
        self.assertEqual(sealed, self.run_at('calibrate', seat='north', certificate='a'))
        self.rejected('unverified', 'calibrate', seat='north', certificate='b')
        self.assertEqual([sealed], self.run_at('certificates')['certificates'])

    def test_bench_certificate_needs_all_registered_positions_including_cuts(self):
        broken = [{'mark': i, 'native': 2*i} for i in (0, 2, 4, 6, 7, 8)]
        self.rejected('invalid', 'bench', seat='north', certificate='a', positions=broken)
        good = self.bench()
        self.assertEqual('bench', good['body']['source'])
        self.assertEqual('13', good['body']['positions']['5'])
        self.assertEqual(good, self.bench())
        self.assertFalse(self.run_at('certificates', seat='south')['certificates'])

    def test_exact_native_brackets_for_equality_and_both_exteriors(self):
        self.bench()
        inside = self.run_at('native-brackets', certificate='a', native='7')
        target = {'mark': '2', 'native': '7'}
        self.assertEqual(target, inside['lower'])
        self.assertEqual(target, inside['upper'])
        self.assertIsNone(self.run_at('native-brackets', certificate='a', native=2)['lower'])
        self.assertIsNone(self.run_at('native-brackets', certificate='a', native=20)['upper'])

    def test_seat_coordinates_are_not_compared_as_if_commensurate(self):
        self.bench()
        self.bench(stamp='b', offset=4)
        spread = self.run_at('compare-certificates', first='a', second='b')
        self.assertEqual('1', spread['largest'])
        self.assertFalse(spread['unchanged'])
        self.assertTrue(all(row['offset'] == '1' for row in spread['anchors']))
        self.bench(seat='south', stamp='c')
        self.rejected('seat-mismatch', 'compare-certificates', first='a', second='c')

    def test_fractions_preserve_small_scale_with_a_large_exact_origin(self):
        from fractions import Fraction

        marks = range(0, 10, 2)
        readings = [str(Fraction(99_999_997, 3) + Fraction(i, 6)) for i in marks]
        self.swept(pair=zip(marks, readings))
        self.swept(pass_id='return', pair=zip(marks, readings))
        report = self.run_at('diagnose', seat='north')
        self.assertEqual('sound', report['status'])
        self.assertEqual(readings, report['points'])
        self.assertEqual(str(Fraction(99_999_997, 3) + Fraction(5, 6)), report['positions']['5'])
        self.assertEqual(['out', 'return'], report['support'])
