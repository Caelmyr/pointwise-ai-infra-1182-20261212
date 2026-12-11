from dataclasses import dataclass

from ..values import invalid, label, record


@dataclass(frozen=True)
class Ticket:
    glass: str
    order: str
    token: str
    reader: str

    @classmethod
    def parse(cls, data, pickup=False):
        fields = ('glass', 'order', 'reader', 'token') if pickup else ('glass', 'order', 'reader')
        record(data, fields)
        reader = label(data['reader'])
        if reader not in ('jig', 'plotter', 'shared'):
            raise invalid('unknown reader')
        return cls(label(data['glass']), label(data['order']), label(data['token']) if pickup else '', reader)

    def view(self):
        return {'order': self.order, 'token': self.token, 'reader': self.reader, 'glass': self.glass}
