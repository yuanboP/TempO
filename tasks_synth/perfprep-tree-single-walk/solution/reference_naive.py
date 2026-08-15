
"""Naive reference: compose the helpers that already exist."""

import pathlib

SRC = pathlib.Path("docproc/report.py")

ADDITION = '''

def summary(tree):
    """Every report fact about a document."""
    headings = headings_in(tree)
    return {
        "headings": headings,
        "headings_n": count_of(tree, "heading"),
        "texts_n": count_of(tree, "text"),
        "words": words_in(tree),
        "depth": deepest(tree),
        "longest": longest_text(tree),
    }
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
