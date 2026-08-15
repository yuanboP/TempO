
"""Small reports over a document."""

from .nodes import visit


def count_of(tree, kind):
    """How many nodes of a kind the document has."""
    total = 0

    def look(node):
        nonlocal total
        if node.kind == kind:
            total += 1

    visit(tree, look)
    return total


def deepest(tree):
    """The depth of the deepest node, counting the root as zero."""
    best = 0

    def look(node, depth=0):
        nonlocal best
        best = max(best, depth)
        for child in node.children:
            look(child, depth + 1)

    look(tree)
    return best


def words_in(tree):
    """How many whitespace-separated words the document holds."""
    total = 0

    def look(node):
        nonlocal total
        total += len(node.text.split())

    visit(tree, look)
    return total


def headings_in(tree):
    """The heading text, in document order."""
    found = []

    def look(node):
        if node.kind == "heading":
            found.append(node.text)

    visit(tree, look)
    return found


def longest_text(tree):
    """The longest single run of text in the document."""
    best = ""

    def look(node):
        nonlocal best
        if len(node.text) > len(best):
            best = node.text

    visit(tree, look)
    return best
