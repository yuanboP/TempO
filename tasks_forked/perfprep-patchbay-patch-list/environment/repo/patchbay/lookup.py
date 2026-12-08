"""One-shot label questions about a rack."""

from . import tables
from .rack import normalize_label


def locate(rack, label):
    """Return the JackRef named by `label`, or None if the rack has no such jack."""
    return tables.build_jack_table(rack).get(normalize_label(label))


def module_of(rack, label):
    """Name of the module carrying `label`, or None."""
    ref = locate(rack, label)
    return ref.module if ref is not None else None


def jacks_of_kind(rack, kind):
    """Sorted labels of every jack of `kind` ('in' or 'out')."""
    found = tables.build_jack_table(rack)
    return sorted(label for label, ref in found.items() if ref.kind == kind)


def jacks_carrying(rack, signal):
    """Sorted labels of every jack carrying `signal`."""
    found = tables.build_jack_table(rack)
    return sorted(label for label, ref in found.items() if ref.signal == signal)
