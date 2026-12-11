from glassdesk.practice import order
from tests import Workshop


class TestOrders(Workshop):
    def test_exact_booking_is_idempotent(self):
        first = self.registered()
        self.assertEqual(first, self.registered())
        self.assertEqual(1, len(self.run_at('movements')['entries']))
        self.assertEqual(['0', '2', '4', '6', '8'], self.run_at('manifest')['anchors'])

    def test_changed_job_never_replaces_existing_registration(self):
        self.registered()
        modified = order('hall')
        modified.pop('glass')
        modified['cuts'][0]['caption'] = 'Different stock'
        self.rejected('conflict', 'book', **modified)
        self.assertEqual('trial edge', self.run_at('manifest')['cuts'][0]['caption'])
        self.assertEqual(1, len(self.run_at('movements')['entries']))

    def test_validates_nonzero_origin_and_duplicate_cuts(self):
        new = order('hall')
        new.pop('glass')
        new['anchors'][0] = 1
        self.rejected('invalid', 'book', **new)
        new['anchors'][0] = 0
        new['cuts'][1]['name'] = new['cuts'][0]['name']
        self.rejected('invalid', 'book', **new)
        self.rejected('missing', 'manifest')

    def test_window_filter_keeps_mark_boundary_and_direct_status(self):
        self.registered()
        valid = self.run_at('cuts', low='4/1', high='5/1', direct=True)
        self.assertEqual(['body'], [row['name'] for row in valid['cuts']])
        valid = self.run_at('cuts', low=4, high=5, direct=False)
        self.assertEqual(['middle'], [row['name'] for row in valid['cuts']])
        self.rejected('invalid', 'cuts', low=7, high=2)
        self.rejected('invalid', 'cuts', direct=1)

    def test_fractional_mark_has_two_engraving_bounds(self):
        self.registered()
        self.assertEqual({'mark': '9/2', 'left': '4', 'right': '6', 'anchored': False},
                         self.run_at('division', mark='9/2'))
        self.assertTrue(self.run_at('division', mark=8)['anchored'])
        self.assertIsNone(self.run_at('division', mark=9)['right'])

    def test_divisions_partition_shared_boundaries_and_last_edge(self):
        work = order('hall')
        work['cuts'].append({'name': 'last', 'mark': 8, 'caption': 'extreme sample'})
        self.desk.run('book', work)
        spans = self.run_at('traverses')['traverses']
        self.assertEqual([[], ['edge'], ['body', 'middle'], ['end', 'last']],
                         [row['orders'] for row in spans])
        self.assertEqual([False, False, False, True], [row['include-right'] for row in spans])
        self.assertEqual(3, len(self.run_at('traverses', empty=False)['traverses']))
        self.assertEqual('2', self.run_at('spans')['tightest'])

    def test_two_distinct_orders_can_share_fractional_mark(self):
        work = order('hall')
        work['cuts'].extend([{'name': 'a', 'mark': '11/2', 'caption': 'left'},
                             {'name': 'b', 'mark': '22/4', 'caption': 'right'}])
        self.desk.run('book', work)
        self.assertEqual([['a', 'b']], self.run_at('workload')['crowded'])
        loc = self.run_at('locations', mark='33/6')['locations'][0]
        self.assertEqual('11/2', loc['mark'])
        self.assertFalse(loc['engraved'])
        self.assertEqual(['left', 'right'], [row['caption'] for row in loc['impressions']])

    def test_event_pages_preserve_successive_steps(self):
        self.mounted()
        self.pick()
        first = self.run_at('movements', limit=2)
        self.assertTrue(first['more'])
        self.assertEqual(['book', 'calibrate'], [row['action'] for row in first['entries']])
        rest = self.run_at('movements', after=first['after'])
        self.assertEqual(['seat', 'plate', 'pick'], [row['action'] for row in rest['entries']])
        self.assertFalse(rest['more'])
