from dataclasses import dataclass
from fractions import Fraction

from ..values import invalid, label, many, measure, record


@dataclass(frozen=True)
class LinearScale:
    gain: Fraction
    zero: Fraction

    @classmethod
    def between(cls, first_mark, last_mark, first_reading, last_reading):
        gain = (last_reading-first_reading) / (last_mark-first_mark)
        return cls(gain, first_reading-gain*first_mark)

    def at(self, position):
        return self.gain * position + self.zero


def stations(order):
    return sorted({Fraction(x) for x in order['anchors']} | {Fraction(row['mark']) for row in order['cuts']})


def native_at(certified, mark):
    return Fraction(certified['positions'][str(mark)])


@dataclass(frozen=True)
class Bench:
    seat: str
    certificate: str
    positions: dict
    points: tuple

    @classmethod
    def parse(cls, data, plan):
        record(data, ('glass', 'seat', 'certificate', 'positions'))
        marks = stations(plan)
        positions = {}
        for row in many(data['positions'], len(marks), len(marks)):
            record(row, ('mark', 'native'))
            mark = measure(row['mark'])
            if mark in positions:
                raise invalid('bench repeated a registered coordinate')
            positions[mark] = measure(row['native'])
        if sorted(positions) != marks:
            raise invalid('bench register must cover exactly the engraved and ordered positions')
        values = [positions[x] for x in marks]
        if sorted(set(values)) != values:
            raise invalid('bench measurements must keep physical order and separation')
        points = tuple(positions[Fraction(x)] for x in plan['anchors'])
        return cls(label(data['seat']), label(data['certificate']), positions, points)

    def view(self):
        return {'seat': self.seat, 'certificate': self.certificate,
                'positions': {str(mark): str(reading) for mark, reading in self.positions.items()},
                'points': list(map(str, self.points)), 'source': 'bench'}
