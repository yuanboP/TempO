"""Access to the stylesheet library."""

from . import library, stylesheet


class SheetRegistry(object):
    def __init__(self, sources=None):
        self._sources = dict(library.sources() if sources is None else sources)

    def __repr__(self):
        return "SheetRegistry(%d sheets)" % (len(self._sources),)

    def ids(self):
        return sorted(self._sources)

    def source(self, sheet_id):
        try:
            return self._sources[sheet_id]
        except KeyError:
            raise KeyError("no such sheet %r" % (sheet_id,))

    def extends(self, sheet_id):
        return self.source(sheet_id).get("extends")

    def sheet(self, sheet_id, stock):
        return stylesheet.compile_sheet(sheet_id, self._sources, stock)


def house_registry():
    return SheetRegistry()
