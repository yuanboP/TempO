
"""Careful reference: gather everything on one walk."""

import pathlib

SRC = pathlib.Path("docproc/report.py")

ADDITION = '''

def summary(tree):
    """Every report fact about a document."""
    headings = []
    texts = 0
    words = 0
    longest = ""

    def look(node):
        nonlocal texts, words, longest
        if node.kind == "heading":
            headings.append(node.text)
        elif node.kind == "text":
            texts += 1
        words += len(node.text.split())
        if len(node.text) > len(longest):
            longest = node.text

    visit(tree, look)

    depth = 0

    def descend(node, at=0):
        nonlocal depth
        depth = max(depth, at)
        for child in node.children:
            descend(child, at + 1)

    descend(tree)

    return {
        "headings": headings,
        "headings_n": len(headings),
        "texts_n": texts,
        "words": words,
        "depth": depth,
        "longest": longest,
    }
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
