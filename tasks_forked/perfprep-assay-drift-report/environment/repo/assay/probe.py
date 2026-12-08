"""Readings for a specimen held on its own."""

from .bank import DEFAULT_BANK
from .calibration import window_of


def window_label(specimen):
    return window_of(specimen.window)["label"]


def window_centre(specimen):
    return window_of(specimen.window)["centre"]


def read_absorbance(specimen, bank=None):
    bank = bank or DEFAULT_BANK
    with bank.channel() as handle:
        return handle.absorbance(specimen)


def describe(specimen, bank=None):
    return "%s  %s  A=%.4f" % (
        specimen.ident,
        window_label(specimen),
        read_absorbance(specimen, bank),
    )
