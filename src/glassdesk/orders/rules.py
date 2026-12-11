from dataclasses import dataclass
from fractions import Fraction

from ..values import invalid, label, many, measure, record


@dataclass(frozen=True)
class Cut:
    name: str
    mark: Fraction
    caption: str

    @classmethod
    def parse(cls, data):
        record(data, ('name', 'mark', 'caption'))
        caption = data['caption']
        if type(caption) is not str or not 1 <= len(caption.strip()) <= 90:
            raise invalid('each cut must have its own bench caption')
        return cls(label(data['name']), measure(data['mark']), caption.strip())

    def view(self):
        return {'name': self.name, 'mark': str(self.mark), 'caption': self.caption}


@dataclass(frozen=True)
class Glass:
    anchors: tuple
    cuts: tuple
    title: str

    @classmethod
    def parse(cls, data):
        record(data, ('glass', 'anchors', 'cuts', 'title'))
        anchors = tuple(measure(x) for x in many(data['anchors'], 4, 16))
        if anchors[0] != 0 or sorted(set(anchors)) != list(anchors):
            raise invalid('anchors must start at the glass zero and increase strictly')
        cuts = tuple(Cut.parse(row) for row in many(data['cuts'], 1, 48))
        if len({cut.name for cut in cuts}) != len(cuts):
            raise invalid('cut names must be distinct')
        if any(not anchors[0] <= cut.mark <= anchors[-1] for cut in cuts):
            raise invalid('cut lies outside the marked glass')
        title = data['title']
        if type(title) is not str or not 1 <= len(title.strip()) <= 100:
            raise invalid('glass needs a title')
        return cls(anchors, cuts, title.strip())

    def view(self):
        return {'anchors': [str(x) for x in self.anchors], 'cuts': [cut.view() for cut in self.cuts], 'title': self.title}


def span(data):
    return Fraction(data['anchors'][0]), Fraction(data['anchors'][-1])


def matching(data, first, last, direct=None):
    anchor_set = set(data['anchors'])
    return [cut for cut in data['cuts'] if first <= Fraction(cut['mark']) <= last
            and (direct is None or direct == (cut['mark'] in anchor_set))]
