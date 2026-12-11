from tests import Workshop


class TestTakes(Workshop):
    def test_retry_replays_same_receipt_without_consuming_a_second_cut(self):
        self.mounted()
        first = self.pick()
        self.assertEqual(first, self.pick())
        self.rejected('token-conflict', 'pick', order='middle', token='parcel', reader='shared')
        self.rejected('issued', 'pick', order='edge', token='different', reader='shared')
        self.assertEqual({'plate': 'main', 'sent': 1, 'remaining': ['body', 'end', 'middle'], 'sent_bytes': 20},
                         self.run_at('packing'))

    def test_unsupported_reader_is_rejected_atomically_then_same_token_succeeds(self):
        self.mounted('pin')
        before = self.run_at('movements')
        self.rejected('reader', 'pick', order='edge', token='parcel', reader='plotter')
        self.assertEqual(before, self.run_at('movements'))
        receipt = self.pick(reader='jig')
        self.assertEqual('7', receipt['body']['readback']['native'])
        media = self.run_at('media', token='parcel', reader='shared')
        self.assertEqual({'shape': 'pin', 'native': '7', 'reader': 'shared'}, media['impression'])

    def test_outside_advertised_opening_does_not_reserve_token_or_stock(self):
        self.mounted(high=11)
        self.rejected('aperture', 'prepare', order='middle', reader='shared')
        self.rejected('aperture', 'pick', order='middle', token='parcel', reader='shared')
        self.rejected('missing', 'receipt', token='parcel')
        self.assertIn('middle', self.run_at('packing')['remaining'])
        edge = self.pick()
        self.assertEqual(edge, self.run_at('receipt', token='parcel'))
        self.assertEqual('11', self.pick(order='body', token='boundary')['body']['readback']['native'])

    def test_viewed_impression_matches_issued_media_bytes(self):
        self.mounted()
        pending = self.run_at('prepare', order='middle', reader='plotter')
        self.assertEqual([], self.run_at('picked')['takes'])
        done = self.pick(order='middle', reader='plotter')
        for field in ('payload', 'readback', 'opening', 'seal'):
            self.assertEqual(pending[field], done['body'][field])
        self.rejected('reader', 'media', token='parcel', reader='jig')

    def test_receiver_grouped_ledger_reads_actual_bytes_and_cuts(self):
        mount = self.mounted()
        first = self.pick(order='body', reader='shared')
        self.pick(order='edge', reader='plotter', token='edge')
        report = self.run_at('receiving-ledger', reader='shared')['readers'][0]
        self.assertEqual([mount['step']], report['openings'])
        self.assertEqual(20, report['media-bytes'])
        self.assertEqual([{'order': 'body', 'at': '11'}], report['orders'])
        page = self.run_at('picked', limit=1)
        self.assertTrue(page['more'])
        self.assertEqual(first, page['takes'][0])
        self.assertEqual('edge', self.run_at('picked', after=first['step'])['takes'][0]['name'])

    def test_plate_usage_balances_issued_bytes_with_remaining_locations(self):
        self.mounted('pin')
        self.pick()
        stats = self.run_at('plate-usage')['usage']
        self.assertEqual([{'mark': '2', 'sent': 1, 'waiting': 0, 'bytes': 20},
                          {'mark': '4', 'sent': 0, 'waiting': 1, 'bytes': 0}], stats)
        self.assertIsNotNone(self.run_at('cut-history', order='edge')['receipt'])
        self.assertFalse(self.run_at('cut-history', order='end')['covered'])
        self.assertEqual('parcel', self.run_at('opening-receipts', certificate='a')['takes'][0]['token'])

    def test_distinct_cuts_can_share_a_native_position_without_sharing_a_receipt(self):
        from glassdesk.practice import order

        plan = order('hall')
        plan['cuts'].append({'name': 'spare', 'mark': 2, 'caption': 'matching spare glass'})
        self.desk.run('book', plan)
        self.bench()
        self.install()
        self.run_at('press', shape='pin', edition='main')
        first = self.pick('edge', 'first')
        spare = self.pick('spare', 'spare')
        self.assertNotEqual(first['step'], spare['step'])
        self.assertEqual(first['body']['payload'], spare['body']['payload'])
        self.assertEqual(['body'], self.run_at('packing')['remaining'])
        self.assertTrue(self.run_at('audit')['valid'])
