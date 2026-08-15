
"""Descending into a parsed document."""


def descend(node, path=()):
    """Yield (dotted path, value) for every leaf under this node."""
    if isinstance(node, dict):
        for key, value in node.items():
            yield from descend(value, path + (str(key),))
    else:
        yield ".".join(path), node


def leaves(document):
    """Every leaf of a document, as a list."""
    return list(descend(document))
