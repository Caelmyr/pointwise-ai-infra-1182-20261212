from fractions import Fraction

from glassdesk.survey.contracts import ProjectiveScale
from glassdesk.values import Refusal
from tests import Workshop


TILTED = {
    'first': ['0', '10', '120/7', '45/2', '80/3'],
    'second': ['5', '18', '80/3', '230/7', '75/2'],
    'distorted': ['0', '10', '127/7', '45/2', '80/3'],
}


class TestTiltedSurvey(Workshop):
    def setUp(self):
        super().setUp()
        self.registered()

    def sweep_seat(self, seat, readings):
        marks = (0, 2, 4, 6, 8)
        for pass_id in ('out', 'back'):
            self.run_at('sweep', seat=seat, **{'pass': pass_id},
                        samples=[{'mark': x, 'native': y} for x, y in zip(marks, readings)])

    def test_projective_fit_is_exact_and_keeps_rationals(self):
        marks = tuple(Fraction(x) for x in (0, 2, 4, 6, 8))
        readings = [Fraction(x) for x in TILTED['first']]
        guide = ProjectiveScale.fit(marks, readings)
        self.assertEqual((Fraction(6), Fraction(0), Fraction(1, 10)),
                         (guide.a, guide.b, guide.c))
        self.assertEqual(Fraction(-10), guide.pole)
        self.assertTrue(guide.valid(marks, readings))
        # interior ordered cut marks interpolate with the original precision
        self.assertEqual(Fraction(20), guide.at(Fraction(5)))
        self.assertEqual(Fraction(420, 17), guide.at(Fraction(7)))

    def test_straight_observations_stay_an_affine_projection(self):
        marks = tuple(Fraction(x) for x in (0, 2, 4, 6, 8))
        readings = [3*x - 1 for x in marks]
        guide = ProjectiveScale.fit(marks, readings)
        self.assertEqual(Fraction(0), guide.c)
        self.assertIsNone(guide.pole)
        self.assertTrue(guide.valid(marks, readings))
        self.assertEqual(Fraction(14), guide.at(Fraction(5)))

    def test_repeated_tilted_passes_become_perspective_certificates(self):
        for seat, readings in TILTED.items():
            self.sweep_seat(seat, readings)
        first = self.run_at('diagnose', seat='first')
        second = self.run_at('diagnose', seat='second')
        self.assertEqual('sound', first['status'])
        self.assertEqual('sound', second['status'])
        self.assertEqual('perspective', first['projection']['kind'])
        self.assertEqual('-10', first['projection']['pole'])
        self.assertEqual('-8', second['projection']['pole'])
        # every engraved and ordered cut station has a native reading
        self.assertEqual(['0', '10', '120/7', '20', '45/2', '420/17', '80/3'],
                         [first['positions'][str(x)] for x in (0, 2, 4, 5, 6, 7, 8)])
        certificate = self.run_at('calibrate', seat='first', certificate='a')['body']
        self.assertEqual(first['positions'], certificate['positions'])
        self.assertEqual(first['projection'], certificate['projection'])
        self.assertEqual('20', self.run_at('reading', certificate='a', mark=5)['at'])

    def test_repeatable_but_unprojectable_marks_are_off_scale(self):
        self.sweep_seat('distorted', TILTED['distorted'])
        report = self.run_at('diagnose', seat='distorted')
        self.assertEqual('off-scale', report['status'])
        self.assertNotIn('positions', report)
        self.rejected('unverified', 'calibrate', seat='distorted', certificate='x')

    def test_evidence_states_remain_distinct(self):
        # no complete pair: insufficient evidence
        self.sweep_seat('first', TILTED['first'])
        self.assertEqual(2, len(self.run_at('pass-map', seat='first')['pass-map']))
        self.run_at('sweep', seat='lonely', **{'pass': 'only'},
                    samples=[{'mark': 0, 'native': 1}, {'mark': 2, 'native': 2}])
        self.assertEqual('need-passes', self.run_at('diagnose', seat='lonely')['status'])
        # a disagreeing third complete pass: fixed-point inconsistency
        self.run_at('sweep', seat='first', **{'pass': 'refit'},
                    samples=[{'mark': x, 'native': 2*x + 1} for x in (0, 2, 4, 6, 8)])
        self.assertEqual('disagreement', self.run_at('diagnose', seat='first')['status'])
        # the untouched second seat still certifies and stays idempotent
        self.sweep_seat('second', TILTED['second'])
        sealed = self.run_at('calibrate', seat='second', certificate='b')
        self.assertEqual(sealed, self.run_at('calibrate', seat='second', certificate='b'))
        self.rejected('unverified', 'calibrate', seat='first', certificate='c')

    def test_reversal_collapse_and_in_span_pole_never_certify(self):
        marks = (0, 2, 4, 6, 8)
        for seat, readings in [('reverse', [10, 8, 6, 4, 2]), ('constant', [5]*5)]:
            for pass_id in ('out', 'back'):
                self.run_at('sweep', seat=seat, **{'pass': pass_id},
                            samples=[{'mark': x, 'native': y} for x, y in zip(marks, readings)])
            self.assertEqual('off-scale', self.run_at('diagnose', seat=seat)['status'])

    def test_pole_inside_the_glass_is_rejected_even_when_points_match(self):
        # The validator must reject a singularity anywhere on the registered
        # glass, including one lying between directly observed marks.
        marks = tuple(Fraction(x) for x in (0, 2, 4, 6, 8))
        # y = 2x/(1-x/5): pole at x = 5, between the engraved marks 4 and 6
        guide = ProjectiveScale(Fraction(2), Fraction(0), Fraction(-1, 5))
        self.assertEqual(Fraction(5), guide.pole)
        readings = [guide.at(x) for x in marks]
        # observations themselves are finite; it is the in-span pole that fails
        self.assertFalse(guide.valid(marks, readings))
