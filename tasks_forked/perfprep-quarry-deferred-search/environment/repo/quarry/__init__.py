
"""A small search package."""

from .index import Index, build_index
from .deferred import defer

__all__ = ["Index", "build_index", "defer"]
