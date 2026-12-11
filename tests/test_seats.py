from tests import Workshop


class TestSeats(Workshop):
    def setUp(self):
        super().setUp()
        self.registered()
        self.bench()

    def test_exact_install_retry_does_not_record_second_mount(self):
        first = self.install()
        self.assertEqual(first, self.install())
        self.assertEqual([first], self.run_at('seat-history')['openings'])
        self.assertEqual(first, self.run_at('active'))

    def test_new_seat_requires_its_own_checked_certificate(self):
        self.rejected('seat-evidence', 'install', seat='south', certificate='a', previous=None, low=0, high=9)
        self.rejected('missing', 'active')
        self.bench(seat='south', stamp='b')
        second = self.install(seat='south', stamp='b')
        self.assertEqual('b', second['name'])
        self.assertEqual('south', second['body']['seat'])

    def test_stale_previous_cannot_undo_a_successful_replacement(self):
        first = self.install()
        self.bench(seat='south', stamp='b')
        second = self.install(seat='south', stamp='b', previous='a', high=20)
        self.rejected('seat-moved', 'install', seat='north', certificate='a', previous=None, low=0, high=22)
        self.assertEqual(first, self.run_at('active', step=second['step']-1))
        self.assertEqual(second, self.run_at('active'))
        self.assertEqual([first, second], self.run_at('seat-history')['openings'])

    def test_exact_boundary_positions_and_one_sided_clearance(self):
        self.install(low='1/3', high='4/3')
        check = self.run_at('sight', native=['1/4', '1/3', 1, '4/3', '3/2'])
        self.assertEqual([False, True, True, True, False], [row['inside'] for row in check['checked']])
        fit = self.run_at('clearance', low='1/2', high='3/2')
        self.assertEqual(('1/6', '-1/6', False), (fit['left-clearance'], fit['right-clearance'], fit['fits']))
        self.rejected('invalid', 'clearance', low=2, high=1)

    def test_alternate_seat_is_not_compared_on_native_scale(self):
        first = self.install()
        self.bench(seat='south', stamp='b')
        self.install(seat='south', stamp='b', previous='a', low=3, high=10)
        observed = self.run_at('opening-change', certificate='b')
        self.assertFalse(observed['same-seat'])
        self.assertEqual(first['step'], observed['previous'])
        self.assertIsNone(observed['change'])
        read = self.run_at('opening-witnesses')['anchor-access']
        self.assertEqual([True, True, False, False, False], [item['allowed'] for item in read])

    def test_revisited_seat_common_window_is_exact_intersection(self):
        self.install(low=0, high=10)
        self.bench(stamp='b')
        self.install(stamp='b', previous='a', low=8, high=13)
        self.assertEqual({'seat': 'north', 'visits': 2, 'overall': ['0', '13'], 'common': ['8', '10']},
                         self.run_at('seat-bounds', seat='north'))
        self.bench(stamp='c')
        self.install(stamp='c', previous='b', low=11, high=14)
        self.assertIsNone(self.run_at('seat-bounds', seat='north')['common'])
        self.assertEqual(['10', '5', '3'], [item['width'] for item in self.run_at('travel')['openings']])

    def test_installation_rejects_a_certificate_from_a_prior_visit(self):
        first = self.install()
        self.bench(stamp='b')
        active = self.install(stamp='b', previous='a')
        self.rejected('seat-reused', 'install', seat='north', certificate='a', previous='b', low=1, high=22)
        self.assertEqual(active, self.run_at('active'))
        self.assertEqual(first, self.run_at('active', step=first['step']))
