"""stencil -- label plates for the shipping desk."""

from .grammar import LayoutError, parse_layout, placeholder_names, walk
from .library import Library, UnknownPlate
from .plates import PLATES
from .press import Press
from .validate import check_library, check_plate

__all__ = [
    "LayoutError",
    "Library",
    "PLATES",
    "Press",
    "UnknownPlate",
    "check_library",
    "check_plate",
    "parse_layout",
    "placeholder_names",
    "standard_library",
    "standard_press",
    "walk",
]


def standard_library():
    library = Library(PLATES)
    report = check_library(library)
    if report:
        raise ValueError("shipped plates are not clean: %r" % (report,))
    return library


def standard_press():
    return Press(standard_library())
