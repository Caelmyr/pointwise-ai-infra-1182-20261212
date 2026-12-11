from dataclasses import dataclass
from fractions import Fraction

from ..values import invalid, label, many, measure, record


def _determinant(matrix):
    (a, b, c), (d, e, f), (g, h, i) = matrix
    return a*(e*i-f*h) - b*(d*i-f*g) + c*(d*h-e*g)


@dataclass(frozen=True)
class ProjectiveScale:
    """A single perspective projection y = (a*x + b)/(c*x + 1) of the glass line.

    The affine straight-on seat is the special case c = 0.  Every coefficient
    stays an exact rational so interpolated native readings never lose the
    precision of the original sweep fractions.
    """

    a: Fraction
    b: Fraction
    c: Fraction

    @classmethod
    def fit(cls, marks, readings):
        triples = list(zip(marks, readings))[:3]
        # a*x + b - c*x*y = y, solved exactly from the first three observations.
        base = [[x, Fraction(1), -x*y] for x, y in triples]
        determinant = _determinant(base)
        if determinant == 0:
            return None
        solved = []
        for column in range(3):
            matrix = [row[:] for row in base]
            for row, (_, y) in zip(matrix, triples):
                row[column] = y
            solved.append(_determinant(matrix) / determinant)
        return cls(*solved)

    def at(self, position):
        return (self.a*position + self.b) / (self.c*position + 1)

    @property
    def pole(self):
        return None if self.c == 0 else -1/self.c

    def valid(self, anchors, readings):
        """No reversal, collapsed marks or singularity on the registered glass."""
        pole = self.pole
        if pole is not None and Fraction(anchors[0]) <= pole <= Fraction(anchors[-1]):
            return False
        if any(self.at(x) != y for x, y in zip(anchors, readings)):
            return False
        return all(readings[index] < readings[index+1] for index in range(len(readings)-1))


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
