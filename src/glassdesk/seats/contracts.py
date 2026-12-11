from dataclasses import dataclass
from fractions import Fraction

from ..values import invalid, label, measure, record


@dataclass(frozen=True)
class Opening:
    seat: str
    certificate: str
    previous: str | None
    low: Fraction
    high: Fraction

    @classmethod
    def parse(cls, data):
        record(data, ('glass', 'seat', 'certificate', 'previous', 'low', 'high'))
        start, stop = measure(data['low']), measure(data['high'])
        if start >= stop:
            raise invalid('a camera opening needs a positive width')
        prior = label(data['previous']) if data['previous'] is not None else None
        return cls(label(data['seat']), label(data['certificate']), prior, start, stop)

    def view(self):
        return {'seat': self.seat, 'certificate': self.certificate, 'previous': self.previous,
                'low': str(self.low), 'high': str(self.high)}


def admits(opening, position):
    return Fraction(opening['low']) <= position <= Fraction(opening['high'])
