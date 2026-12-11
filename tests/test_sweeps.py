from tests import Workshop


class TestSweeps(Workshop):
    def setUp(self):
        super().setUp()
        self.registered()

    def test_equivalent_units_and_reversed_order_replay_one_pass(self):
        pairs = [(0, 3), (2, 7), (4, 11), (6, 15), (8, 19)]
        seen = self.swept(pair=pairs)
        replay = self.swept(pair=[(str(x), f'{2*y}/2') for x, y in reversed(pairs)])
        self.assertEqual(seen, replay)
        self.assertEqual(1, len(self.run_at('passes', seat='north')['passes']))
        self.assertEqual(['0', '2', '4', '6', '8'], sorted(seen['body']['samples']))

    def test_same_pass_changed_value_is_rejected_with_original_value(self):
        first = self.swept(pair=[(0, 0), (2, None)])
        self.rejected('conflict', 'sweep', seat='north', **{'pass': 'out'},
                      samples=[{'mark': 2, 'native': 5}, {'mark': 0, 'native': 7}])
        self.assertEqual(first, self.run_at('passes', seat='north')['passes'][0])
        self.assertEqual(0, len(self.run_at('witnesses', seat='north', mark=2)['anchors'][0]['readings']))

    def test_masked_anchors_do_not_disguise_observed_zero(self):
        self.swept(pair=[(0, 0), (2, None), (6, 9)])
        self.swept(pass_id='back', pair=[(0, 0), (8, 12)])
        counts = self.run_at('coverage', seat='north')
        self.assertEqual({'passes': 2, 'readings': 4, 'missing': ['2', '4'], 'disagreed': []}, counts)
        observed = self.run_at('repeatability', seat='north')['repeatability']
        self.assertEqual({'mark': '0', 'support': 2, 'extent': '0'}, observed[0])
        self.assertEqual({'mark': '2', 'support': 0, 'extent': None}, observed[1])
        states = self.run_at('blind-runs', seat='north', **{'pass': 'out'})
        self.assertEqual([[{'mark': '2', 'state': 'masked'}, {'mark': '4', 'state': 'absent'}],
                          [{'mark': '8', 'state': 'absent'}]], states['gap-runs'])

    def test_same_pass_name_in_two_seats_names_different_record(self):
        a = self.swept()
        b = self.swept(seat='south', pair=[(0, 42)])
        self.assertNotEqual(a, b)
        self.assertEqual([a], self.run_at('passes', seat='north')['passes'])
        self.assertEqual([b], self.run_at('passes', seat='south')['passes'])
        self.assertEqual([], self.run_at('passes', seat='east')['passes'])

    def test_matched_difference_uses_only_pair_support(self):
        self.swept(pair=[(0, 0), (2, '1/2'), (4, None)])
        self.swept(pass_id='back', pair=[(2, '3/4'), (4, 9), (6, 12)])
        study = self.run_at('compare-passes', seat='north', left='out', right='back')['comparison']
        self.assertEqual([None, '1/4', None, None, None], [row['difference'] for row in study])
        bounds = self.run_at('paired-extent', seat='north', left='out', right='back')
        self.assertEqual({'paired': 1, 'extent': ['1/4', '1/4'], 'extrema': ['2']}, bounds)

    def test_nonexistent_marks_or_duplicate_measurements_are_atomic(self):
        for bad in ([{'mark': 3, 'native': 9}], [{'mark': 2, 'native': 9}, {'mark': '4/2', 'native': 9}]):
            self.rejected('invalid', 'sweep', seat='north', **{'pass': 'out'}, samples=bad)
        self.assertEqual([], self.run_at('passes', seat='north')['passes'])
        self.assertEqual(1, len(self.run_at('movements')['entries']))

    def test_condensed_map_does_not_count_two_partials_as_complete(self):
        self.swept(pair=[(0, 3), (2, 7), (4, 11)])
        self.swept(pass_id='back', pair=[(6, 15), (8, 19)])
        self.swept(pass_id='extra')
        result = self.run_at('pass-map', seat='north')['pass-map']
        self.assertEqual([False, False, True], [part['complete'] for part in result])
        self.assertEqual([3, 2, 5], [part['usable'] for part in result])
        self.assertEqual([2, 3, 0], [part['unseen'] for part in result])
        self.assertEqual('need-passes', self.run_at('diagnose', seat='north')['status'])

    def test_capacity_rejects_seventeenth_pass_without_blocking_replay(self):
        original = self.swept(pass_id='r0')
        for index in range(1, 16):
            self.swept(pass_id=f'r{index}')
        self.assertEqual(original, self.swept(pass_id='r0'))
        self.rejected('passes-full', 'sweep', seat='north', **{'pass': 'r16'},
                      samples=[{'mark': 2, 'native': 9}])
        self.assertEqual(16, len(self.run_at('passes', seat='north')['passes']))
