"""The bench rack.

Benches live on the rack between jobs; a job takes one off and puts it back.
"""

from contextlib import contextmanager

from .spectra import Bench, ILLUMINANTS

_RACK = {}


def normalise(illuminant):
    """Return the canonical name of *illuminant*."""
    name = str(illuminant).strip().upper()
    if name not in ILLUMINANTS:
        raise KeyError("unknown illuminant: %r" % (illuminant,))
    return name


def bench_for(illuminant):
    """Return a bench set up for *illuminant*."""
    return Bench(normalise(illuminant))


@contextmanager
def leased(illuminant):
    """Take a bench for *illuminant* off the rack and put it back after."""
    name = normalise(illuminant)
    bench = _RACK.pop(name, None)
    if bench is None:
        bench = Bench(name)
    try:
        yield bench
    finally:
        _RACK[name] = bench


def racked():
    """Return the illuminants a bench is currently racked for."""
    return sorted(_RACK)
