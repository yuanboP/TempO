
"""Naive reference: one size, one resize."""

import pathlib

SRC = pathlib.Path("imgsvc/thumbnails.py")

ADDITION = '''

def sheet(service, upload, sizes):
    """Every requested thumbnail of one upload."""
    return {name_for(size): service.resize(upload, size) for size in sizes}
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
