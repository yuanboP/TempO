"""Shared protocol text and sample panels for the tests."""

from assaylab.samples import Sample

WATER = """
# routine water panel
require ph
require turbidity
scale turbidity 0.5
flag ph > 8.2 as alkaline
flag turbidity > 3.0 as cloudy
grade cloudy alkaline -> reject
grade cloudy -> rework
default pass
"""

SOIL = """
require lead
require moisture
offset moisture 1.0
flag lead >= 40 as heavy
grade heavy -> reject
"""

PANELS = [
    Sample("S-1", {"ph": 7.0, "turbidity": 2.0, "lead": 10.0, "moisture": 20.0}, batch="B1"),
    Sample("S-2", {"ph": 8.9, "turbidity": 9.0, "lead": 50.0, "moisture": 21.0}, batch="B1"),
    Sample("S-3", {"ph": 7.4, "turbidity": 8.0, "lead": 41.0, "moisture": 19.0}, batch="B2"),
]


def library():
    from assaylab.library import ProtocolLibrary

    return ProtocolLibrary({"water": WATER, "soil": SOIL})
