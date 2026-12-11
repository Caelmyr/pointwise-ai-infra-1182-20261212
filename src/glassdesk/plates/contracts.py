from dataclasses import dataclass
from fractions import Fraction
import struct

from ..values import Refusal, invalid, label, record


HEADER = struct.Struct('>4sqq')
MAGIC = {'pin': b'PIN1', 'plot': b'PLT1'}
READERS = {'pin': 'jig', 'plot': 'plotter'}


@dataclass(frozen=True)
class Impression:
    shape: str
    native: Fraction

    def press(self):
        try:
            return HEADER.pack(MAGIC[self.shape], self.native.numerator, self.native.denominator)
        except struct.error as exc:
            raise Refusal('native-overflow', 'position cannot fit the equipment registers') from exc


def read_as(payload, reader):
    if len(payload) != HEADER.size:
        raise invalid('unexpected impression length')
    magic, n, d = HEADER.unpack(payload)
    if d <= 0 or magic not in MAGIC.values():
        raise invalid('unrecognized impression format')
    shape = next(key for key, value in MAGIC.items() if value == magic)
    if reader not in ('shared', READERS[shape]):
        raise Refusal('reader', 'the reader cannot use this impression')
    return {'shape': shape, 'native': str(Fraction(n, d)), 'reader': reader}


def compatible(shape, reader):
    return reader in ('shared', READERS[shape])


def press_values(data):
    record(data, ('glass', 'edition', 'shape'))
    if data['shape'] not in ('plot', 'pin'):
        raise invalid('unknown pressing machine')
    return label(data['glass']), label(data['edition']), data['shape']
