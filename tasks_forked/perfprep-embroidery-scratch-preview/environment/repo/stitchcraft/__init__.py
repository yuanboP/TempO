"""Pattern tooling for machine embroidery."""

from .errors import PatternError
from .compiler import Program, Stitch, parse_pattern, build_program, compile_source
from .library import PatternLibrary
from .hoops import Hoop, HOOPS, DEFAULT_HOOP
from .studio import StitchStudio, Placement, Preview, check_source

__all__ = [
    "PatternError",
    "Program",
    "Stitch",
    "parse_pattern",
    "build_program",
    "compile_source",
    "PatternLibrary",
    "Hoop",
    "HOOPS",
    "DEFAULT_HOOP",
    "StitchStudio",
    "Placement",
    "Preview",
    "check_source",
]
