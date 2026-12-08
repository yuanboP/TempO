"""Prepared sheets: a stencil read at a particular catalog revision."""

from . import catalog
from . import grammar

_PREPARED = {}


class PreparedSheet(object):
    def __init__(self, name, revision, tree, slots):
        self.name = name
        self.revision = revision
        self.tree = tree
        self.slots = slots

    def __repr__(self):
        return "PreparedSheet(%r, r%d)" % (self.name, self.revision)


def prepared_sheet(name, revision):
    """The sheet ``name`` as filed at ``revision``."""
    key = (name, revision)
    sheet = _PREPARED.get(key)
    if sheet is None:
        tree = grammar.parse_stencil(catalog.stencil_source(name))
        sheet = PreparedSheet(name, revision, tree, grammar.slot_names(tree))
        _PREPARED[key] = sheet
    return sheet


def forget(name=None):
    """Drop prepared sheets for ``name``, or all of them."""
    for key in [k for k in _PREPARED if name is None or k[0] == name]:
        del _PREPARED[key]
