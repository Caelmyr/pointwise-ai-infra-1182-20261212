from dataclasses import dataclass

from ..values import invalid, label, many, measure, record


@dataclass(frozen=True)
class Sweep:
    glass: str
    seat: str
    pass_id: str
    samples: tuple

    @classmethod
    def parse(cls, data, anchors):
        record(data, ('glass', 'seat', 'pass', 'samples'))
        rows = []
        for row in many(data['samples'], 1, len(anchors)):
            record(row, ('mark', 'native'))
            mark = str(measure(row['mark']))
            if mark not in anchors:
                raise invalid('sweep sample has no registered anchor')
            native = str(measure(row['native'])) if row['native'] is not None else None
            rows.append((mark, native))
        if len({mark for mark, _ in rows}) != len(rows):
            raise invalid('each pass may report an anchor only once')
        ordered = sorted(rows, key=lambda row: anchors.index(row[0]))
        return cls(label(data['glass']), label(data['seat']), label(data['pass']), tuple(ordered))

    def view(self):
        return {'seat': self.seat, 'pass': self.pass_id, 'samples': dict(self.samples)}
