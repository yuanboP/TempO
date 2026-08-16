
"""Careful reference: the derived layout is cached per template."""

import pathlib

SRC = pathlib.Path("platen/proof.py")

ADDITION = '''

def describe_all(documents):
    """Where each document's fields will print, in order."""
    from .layouts import for_name

    out = []
    for document in documents:
        layout = for_name(document["template"])
        out.append({field: layout.box(field) for field in document["fields"]
                    if layout.box(field) is not None})
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
