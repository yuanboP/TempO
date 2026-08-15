
"""A very small text template engine."""

from .engine import render
from .template import Template
from .parser import ParseError

__all__ = ["render", "Template", "ParseError"]
