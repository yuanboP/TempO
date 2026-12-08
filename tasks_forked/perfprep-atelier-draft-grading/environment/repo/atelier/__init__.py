"""Atelier: pattern block grading for a made-to-measure workroom."""

from .blocks import BlockError, POINTS, register, intern, lookup, names
from .compiler import Grader, compile_block, load_block
from .grading import grade_size, grade_run, sheet_for, import_submission
from .markers import plan_marker, plan_submission
from . import catalogue

catalogue.seed()

__all__ = [
    "BlockError",
    "POINTS",
    "register",
    "intern",
    "lookup",
    "names",
    "Grader",
    "compile_block",
    "load_block",
    "grade_size",
    "grade_run",
    "sheet_for",
    "import_submission",
    "plan_marker",
    "plan_submission",
    "catalogue",
]
