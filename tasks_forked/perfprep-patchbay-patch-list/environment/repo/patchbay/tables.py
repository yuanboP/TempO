"""Label tables for a rack."""

from . import errors
from .rack import JackRef, normalize_label

_TABLES = {}


def build_jack_table(rack):
    """Walk every module of `rack` and return {normalized label: JackRef}."""
    table = {}
    for module in rack.modules:
        for jack in module.jacks:
            label = normalize_label(jack.label)
            if label in table:
                raise errors.DuplicateLabel(
                    "label %r appears on slot %d and slot %d"
                    % (label, table[label].slot, module.slot)
                )
            table[label] = JackRef(module.slot, module.name, jack)
    return table


def jack_table(rack):
    """The label table for `rack` at its current revision."""
    key = rack.fingerprint()
    table = _TABLES.get(key)
    if table is None:
        table = build_jack_table(rack)
        _TABLES[key] = table
    return table


def forget(rack=None):
    """Drop stored tables, for one rack or for all of them."""
    if rack is None:
        _TABLES.clear()
    else:
        _TABLES.pop(rack.fingerprint(), None)
