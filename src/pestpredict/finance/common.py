"""Validation, compatible product units and monotone break-even search."""

from math import isfinite

ACRE_M2 = 4046.8564224
# Base units: US gallons for volume, pounds for mass. Never mix dimensions.
UNITS = {
    "budget acre": ("budget", 1.0),
    "US gal": ("volume", 1.0),
    "US fl oz": ("volume", 1 / 128),
    "US qt": ("volume", 0.25),
    "US pt": ("volume", 0.125),
    "L": ("volume", 1 / 3.785411784),
    "mL": ("volume", 1 / 3785.411784),
    "lb": ("mass", 1.0),
    "oz wt": ("mass", 1 / 16),
    "kg": ("mass", 2.20462262185),
    "g": ("mass", 0.00220462262185),
}


def nonnegative(**values):
    for name, value in values.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or value < 0:
            raise ValueError(f"{name} must be a finite nonnegative number")


def positive(**values):
    nonnegative(**values)
    if any(value == 0 for value in values.values()):
        raise ValueError(f"{', '.join(values)} must be greater than zero")


def fraction(**values):
    nonnegative(**values)
    if any(value > 1 for value in values.values()):
        raise ValueError(f"{', '.join(values)} must be between zero and one")


def integer(**values):
    nonnegative(**values)
    if any(not isinstance(value, int) for value in values.values()):
        raise ValueError(f"{', '.join(values)} must be whole numbers")


def convert(quantity, source, target):
    nonnegative(quantity=quantity)
    if source not in UNITS or target not in UNITS or UNITS[source][0] != UNITS[target][0]:
        raise ValueError("Incompatible product units; volume and mass need verified density to convert")
    return quantity * UNITS[source][1] / UNITS[target][1]


def last_nonloss(cost, budget):
    """Supremum coverage with cost <= budget, None if even zero is unaffordable."""
    if cost(0) > budget:
        return None
    if cost(1) <= budget:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(70):
        mid = (lo + hi) / 2
        if cost(mid) <= budget:
            lo = mid
        else:
            hi = mid
    return lo
