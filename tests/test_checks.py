import json

from tests import Workshop


class TestChecks(Workshop):
    def test_archived_take_uses_receipt_time_opening_after_new_seat(self):
        earlier = self.mounted()
        first = self.pick()
        self.bench(seat='south', stamp='b', offset=25)
        self.install(seat='south', stamp='b', previous='a', low=28, high=38)
        self.assertEqual(first, self.pick())
        self.assertEqual({'plate': 'main', 'inspected': 1, 'valid': True, 'errors': []}, self.run_at('audit'))
        lineage = self.run_at('provenance', token='parcel')
        self.assertEqual(earlier, lineage['opening'])
        self.assertTrue(lineage['binding-agrees'])
        self.assertEqual('north', lineage['actual-seat'])

    def test_native_scan_uses_exact_closed_filters_and_physical_impressions(self):
        self.mounted()
        first = self.pick()
        second = self.pick(order='middle', token='m')
        motion = self.run_at('scan', after=first['step'], before=second['step'], **{'native-low': '7', 'native-high': '7'})
        self.assertEqual([{'step': first['step'], 'token': 'parcel', 'native': '7', 'shape': 'plot'}], motion['impressions'])
        motion = self.run_at('scan', **{'native-low': '15/2', 'native-high': '13'})
        self.assertEqual(['m'], [row['token'] for row in motion['impressions']])
        self.assertEqual({'range': ['7', '13'], 'distinct': 2}, self.run_at('extent'))

    def test_inventory_joins_only_real_issued_physical_cuts(self):
        self.mounted('pin')
        self.pick()
        entries = self.run_at('inventory')['cuts']
        self.assertEqual([{'order': 'edge', 'mark': '2', 'issued': True},
                          {'order': 'body', 'mark': '4', 'issued': False}], entries)
        rest = self.run_at('stock-residual')
        self.assertEqual(['middle', 'end'], rest['uncovered'])
        self.assertEqual([{'order': 'body', 'predicted-native': '11'}], rest['ready'])

    def test_audit_detects_unchanged_material_with_falsified_observation(self):
        self.mounted()
        archived = self.pick()
        altered = archived['body']
        altered['readback']['native'] = '8'
        with self.desk.journal.scope(True):
            self.desk.journal.db.execute('UPDATE motions SET body=? WHERE step=?', (json.dumps(altered), archived['step']))
        report = self.run_at('audit')
        self.assertFalse(report['valid'])
        self.assertEqual(['decoder'], report['errors'][0]['issues'])
        self.assertEqual('7', self.run_at('media', token='parcel', reader='shared')['impression']['native'])

    def test_diagnostic_partitions_receipts_by_time_of_actual_installation(self):
        first = self.mounted()
        self.pick()
        self.bench(stamp='b')
        second = self.install(stamp='b', previous='a')
        self.assertEqual([{'opening': first['step'], 'seat': 'north', 'total': 1, 'misbound': []}],
                         self.run_at('installation-takes')['installations'])
        self.assertEqual([], self.run_at('opening-receipts', certificate='b')['takes'])
        self.assertEqual(second['step'], self.run_at('active')['step'])

    def test_bad_ranges_do_not_enlarge_audit_cohort(self):
        self.mounted()
        self.pick()
        self.rejected('invalid', 'scan', after=5, before=2)
        self.rejected('invalid', 'scan', **{'native-low': 3, 'native-high': -3})
        self.assertTrue(self.run_at('audit')['valid'])
        self.assertEqual(0, self.run_at('scan', after=100, before=110)['receipt-count'])

    def test_report_counts_actual_receipts_only_across_nonoverlapping_ranges(self):
        self.mounted()
        first = self.pick()
        next_receipt = self.pick(order='body', token='second')
        a = self.run_at('scan', after=0, before=first['step'])['impressions']
        b = self.run_at('scan', after=first['step']+1, before=next_receipt['step'])['impressions']
        full = self.run_at('scan')['impressions']
        self.assertEqual(full, a+b)
        self.assertEqual(['parcel', 'second'], [row['token'] for row in full])
        self.assertEqual(2, self.run_at('audit')['inspected'])
