
"""Careful reference: resolve the deferred index once, the way the planner does."""

import pathlib

SRC = pathlib.Path("quarry/search.py")

ADDITION = '''

def run_all(spec, terms):
    """Documents matching each term in one corpus."""
    from .deferred import defer

    terms = list(terms)
    if not terms:
        return {}
    index = defer(spec).get()
    return {term: index.lookup(term) for term in terms}
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
