from fractions import Fraction
import struct

from glassdesk.plates.contracts import Impression, read_as
from glassdesk.values import Refusal
from tests import Workshop


class TestPlates(Workshop):
    def test_press_cannot_relabel_or_replace_existing_guide(self):
        self.mounted('pin')
        original = self.run_at('plate')
        self.assertEqual(original, self.run_at('press', shape='pin', edition='main'))
        self.rejected('one-plate', 'press', shape='plot', edition='main')
        self.rejected('one-plate', 'press', shape='pin', edition='larger')
        self.assertTrue(self.run_at('seal')['valid'])

    def test_plot_plate_has_between_engraving_inventory_and_signed_bytes(self):
        self.mounted()
        self.assertEqual(['edge', 'body', 'middle', 'end'], [x['order'] for x in self.run_at('plate-layout')['stations']])
        stamp = self.run_at('test-impression', reader='plotter', order='middle')
        self.assertEqual((b'PLT1', 13, 1), struct.unpack('>4sqq', bytes.fromhex(stamp['payload'])))
        self.assertEqual('13', stamp['decoded']['native'])
        self.assertEqual(20, stamp['media-bytes'])

    def test_pin_plate_physically_excludes_unengraved_cuts(self):
        self.mounted('pin')
        view = self.run_at('plate-layout')['stations']
        self.assertEqual([True, True, False, False], [x['covered'] for x in view])
        self.rejected('missing', 'test-impression', order='middle', reader='shared')
        self.rejected('reader', 'die', reader='plotter')
        self.assertEqual('7', self.run_at('die', reader='jig')['readback']['native'])

    def test_plate_window_retains_bench_native_register_and_stable_order(self):
        first = self.mounted()
        by_range = self.run_at('plate-window', low=7, high=13)
        self.assertEqual(first['step'], by_range['seat-step'])
        self.assertEqual(['edge', 'body', 'middle'], [row['order'] for row in by_range['cuts']])
        self.assertEqual(0, self.run_at('plate-window', low='1/2', high='3/4')['count'])
        self.rejected('invalid', 'plate-window', low=2, high=1)

    def test_invalid_or_unrepresentable_impressions_refuse_decoding(self):
        with self.assertRaisesRegex(Refusal, 'registers'):
            Impression('pin', Fraction(2**63)).press()
        for broken in (b'', struct.pack('>4sqq', b'PLT1', 3, -2), struct.pack('>4sqq', b'BADX', 3, 2)):
            with self.assertRaises(Refusal):
                read_as(broken, 'shared')
        encoded = Impression('pin', Fraction(-3, 7)).press()
        self.assertEqual('-3/7', read_as(encoded, 'jig')['native'])

    def test_specimen_strip_returns_exact_digest_and_preserves_order(self):
        self.mounted()
        strip = self.run_at('specimen-strip', orders=['middle', 'edge'], reader='shared')
        self.assertEqual(40, strip['size'])
        self.assertEqual(['middle', 'edge'], [row['order'] for row in strip['parts']])
        self.assertNotEqual(strip['parts'][0]['part-sha'], strip['parts'][1]['part-sha'])
        self.rejected('invalid', 'specimen-strip', orders=['edge', 'edge'], reader='shared')
        self.assertEqual(0, self.run_at('packing')['sent'])

    def test_missing_seat_keeps_plate_unmounted(self):
        self.registered()
        self.rejected('missing', 'release', edition='main')
        self.rejected('missing', 'plate')
        self.bench()
        self.rejected('missing', 'release', edition='main')
        self.install()
        self.assertEqual('plot', self.run_at('release', edition='main')['body']['shape'])
