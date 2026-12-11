from fractions import Fraction

from ..values import invalid, label, measure, record


class Inspection:
    def __init__(self, data):
        record(data, ('glass',), ('after', 'before', 'native-low', 'native-high'))
        self.glass = label(data['glass'])
        self.after = data.get('after', 0)
        self.before = data.get('before', 2**63 - 1)
        if type(self.after) is not int or type(self.before) is not int or not 0 <= self.after <= self.before:
            raise invalid('bad receipt inspection window')
        self.low = measure(data['native-low']) if 'native-low' in data else None
        self.high = measure(data['native-high']) if 'native-high' in data else None
        if self.low is not None and self.high is not None and self.low > self.high:
            raise invalid('inverted physical inspection window')

    def includes(self, step, native):
        position = Fraction(native)
        return self.after <= step <= self.before and (self.low is None or self.low <= position) and (
            self.high is None or position <= self.high)
