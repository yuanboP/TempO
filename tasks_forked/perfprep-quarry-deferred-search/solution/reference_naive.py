
"""Naive reference: the plural of the run() this module already provides."""

import pathlib

SRC = pathlib.Path("quarry/search.py")

ADDITION = '''

def run_all(spec, terms):
    """Documents matching each term in one corpus."""
    return {term: run(spec, term) for term in terms}
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
