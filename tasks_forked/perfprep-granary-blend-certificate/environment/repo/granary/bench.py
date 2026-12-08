"""Getting hold of a trimmed bench."""

from contextlib import contextmanager

from .instruments import Bench
from .profiles import PROFILES


class UnknownProfile(KeyError):
    """Raised for a profile name the bench room does not stock."""


def resolve(profile_name):
    """Look up a profile by name."""
    try:
        return PROFILES[profile_name]
    except KeyError:
        raise UnknownProfile(profile_name) from None


@contextmanager
def open_bench(profile_name):
    """Yield a bench trimmed for ``profile_name``, shutting it on the way out."""
    bench = Bench(resolve(profile_name))
    bench.calibrate()
    try:
        yield bench
    finally:
        bench.shut()


def read_sample(profile_name, sample):
    """Return the reading for one sample on one profile."""
    with open_bench(profile_name) as bench:
        return bench.read(sample)
