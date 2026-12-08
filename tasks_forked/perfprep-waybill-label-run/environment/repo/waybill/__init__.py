
"""A shipping-label package."""

from .bindings import Binding, index
from .template import Template, MissingSlot

__all__ = ["Binding", "index", "Template", "MissingSlot"]
