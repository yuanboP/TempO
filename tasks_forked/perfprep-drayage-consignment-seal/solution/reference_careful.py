
"""Careful reference: the package seals in flight, the way it measures in flight."""

import pathlib

SRC = pathlib.Path("drayage/checks.py")

ADDITION = '''

def seal(consignment):
    """The seal of what a consignment writes."""
    from .sinks import SealSink

    sink = SealSink()
    consignment.write_to(sink)
    return sink.seal()
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
