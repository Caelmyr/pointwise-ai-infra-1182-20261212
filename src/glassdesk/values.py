import json
import re
from fractions import Fraction


class Refusal(Exception):
    def __init__(self, code, message, status=409):
        super().__init__(message)
        self.code = code
        self.status = status

    def view(self):
        return {'error': self.code, 'message': str(self)}


def invalid(message):
    return Refusal('invalid', message, 400)


def missing(label):
    return Refusal('missing', label + ' is not recorded', 404)


def record(data, required, optional=()):
    if not isinstance(data, dict) or set(required) - data.keys() or data.keys() - set(required + optional):
        raise invalid('expected fields ' + ', '.join(required + optional))
    return data


def label(data):
    if type(data) is not str or not re.fullmatch(r'[0-9a-zA-Z][0-9a-zA-Z_.-]{0,39}', data):
        raise invalid('expected a short station identifier')
    return data


def number(data, low, high):
    if type(data) is not int or not low <= data <= high:
        raise invalid(f'expected an integer between {low} and {high}')
    return data


def measure(data):
    if type(data) is int:
        return Fraction(number(data, -10**9, 10**9))
    if type(data) is not str or not re.fullmatch(r'-?[0-9]{1,10}(?:/[1-9][0-9]{0,9})?', data):
        raise invalid('use an integer or an exact fraction')
    value = Fraction(data)
    if abs(value.numerator) > 10**9 or value.denominator > 10**9:
        raise invalid('native measurement exceeds store bounds')
    return value


def many(data, low, high):
    if type(data) is not list or not low <= len(data) <= high:
        raise invalid(f'expected a list of length {low} through {high}')
    return data


def wire(data):
    return json.dumps(data, ensure_ascii=True, sort_keys=True, separators=(',', ':'))
