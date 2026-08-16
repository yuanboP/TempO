
"""The query planner."""

from .deferred import defer


def plan(spec, terms):
    """Resolve every term against one spec's index."""
    index = defer(spec).get()
    return {term: index.lookup(term) for term in terms}


def widest_term(spec, terms):
    """The term matching the most documents."""
    hits = plan(spec, terms)
    return max(terms, key=lambda t: len(hits[t])) if terms else None
