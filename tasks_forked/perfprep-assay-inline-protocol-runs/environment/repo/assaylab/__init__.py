"""assaylab -- protocol driven grading of laboratory sample panels."""

from .samples import Sample, MissingChannel
from .compiler import (
    Protocol,
    ProtocolError,
    Verdict,
    compile_protocol,
)
from .library import ProtocolLibrary, UnknownProtocol

__all__ = [
    "Sample",
    "MissingChannel",
    "Protocol",
    "ProtocolError",
    "Verdict",
    "compile_protocol",
    "ProtocolLibrary",
    "UnknownProtocol",
]

__version__ = "0.6.2"
