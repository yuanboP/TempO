
"""The search surface."""

from .index import build_index


def run(spec, term):
    """Documents matching one term in one corpus."""
    return build_index(spec).lookup(term)


def any_match(spec, term):
    """Whether a term matches anything."""
    return bool(run(spec, term))


def corpus_size(spec):
    """How many documents a spec describes."""
    return len(spec["documents"])
