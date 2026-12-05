"""Explicit unit normalization for guarded laboratory predictions."""
from lab_guards import burette_delivery, pendulum_period

_FACTORS = {'volume': {'mL': 1, 'L': 1000, 'uL': .001}, 'length': {'m': 1, 'cm': .01, 'mm': .001}, 'gravity': {'m/s^2': 1, 'cm/s^2': .01}, 'angle': {'deg': 1}}

def normalize(value, unit, dimension):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('explicit numeric value required')
    try:
        return value * _FACTORS[dimension][unit]
    except (KeyError, TypeError):
        raise ValueError('missing, ambiguous or incompatible unit') from None

def delivery(initial, final, capacity):
    return {'value': burette_delivery(*(normalize(*x, 'volume') for x in (initial, final, capacity))), 'unit': 'mL', 'kind': 'calculated from supplied readings; no refill assumed'}

def period(length, gravity, amplitude):
    return {'value': pendulum_period(normalize(*length, 'length'), normalize(*gravity, 'gravity'), normalize(*amplitude, 'angle')), 'unit': 's', 'kind': 'small-angle ideal pendulum prediction, not observation'}
