
"""Careful reference: hold one decoder for the whole sheet."""

import pathlib

SRC = pathlib.Path("imgsvc/thumbnails.py")

ADDITION = '''

def sheet(service, upload, sizes):
    """Every requested thumbnail of one upload."""
    out = {}
    if not sizes:
        return out
    with service.session() as decoder:
        raster = decoder.decode(upload)
        for size in sizes:
            out[name_for(size)] = decoder.scale(raster, size)
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
