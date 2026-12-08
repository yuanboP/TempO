"""The press: hands a plate name and some bindings, gives back a label."""

from . import grammar
from . import paint


class Press:
    """Prints plates from one library."""

    def __init__(self, library):
        self._library = library
        self._plates = {}

    @property
    def library(self):
        return self._library

    def plate(self, name):
        node = self._plates.get(name)
        if node is None:
            node = grammar.parse_layout(self._library.source(name))
            self._plates[name] = node
        return node

    def forget(self, name=None):
        if name is None:
            self._plates.clear()
        else:
            self._plates.pop(name, None)

    def print_label(self, name, bindings):
        return paint.paint(self.plate(name), bindings)

    def lines(self, name, bindings):
        return paint.lines(self.plate(name), bindings)

    def width(self, name, bindings):
        return max((len(line) for line in self.lines(name, bindings)), default=0)

    def depth(self, name, bindings):
        return len(self.lines(name, bindings))

    def fallbacks(self, name):
        found = {}
        for node in grammar.walk(self.plate(name)):
            if isinstance(node, grammar.Slot) and node.fallback is not None:
                found.setdefault(node.key, node.fallback)
        return found

    def group_kinds(self, name):
        found = {}
        for node in grammar.walk(self.plate(name)):
            if isinstance(node, grammar.Group):
                found.setdefault(node.key, node.kind)
        return found
