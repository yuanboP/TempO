
"""Questions about a document."""

from .walk import descend


def depth_of(config, dotted):
    """How many levels deep a key sits."""
    return len(dotted.split("."))


def leaf_count(config):
    """How many settings a document holds."""
    return sum(1 for _ in descend(config.document))


def any_matching(config, needle):
    """Whether any value contains this text."""
    for _, value in descend(config.document):
        if needle in str(value):
            return True
    return False
