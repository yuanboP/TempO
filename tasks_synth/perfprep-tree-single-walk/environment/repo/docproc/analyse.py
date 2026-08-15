
"""Collectors."""

from .nodes import visit


class Collector:
    """Sees every node during one walk."""

    def start(self):
        pass

    def node(self, node):
        pass

    def result(self):
        return None


class Outline(Collector):
    """The heading text, in document order."""

    def start(self):
        self.headings = []

    def node(self, node):
        if node.kind == "heading":
            self.headings.append(node.text)

    def result(self):
        return self.headings


class Depths(Collector):
    """How many nodes sit at each depth."""

    def start(self):
        self.by_depth = {}
        self._seen = {}

    def node(self, node):
        self.by_depth[node.kind] = self.by_depth.get(node.kind, 0) + 1

    def result(self):
        return self.by_depth


def analyse(tree, collectors):
    """Walk the document once and return every collector's result."""
    for collector in collectors:
        collector.start()
    visit(tree, lambda node: [collector.node(node) for collector in collectors])
    return [collector.result() for collector in collectors]
