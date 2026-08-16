
"""Proofing individual documents."""

from .layouts import derive
from .templates import named


def describe(document):
    """Where each of a document's fields will print."""
    layout = derive(named(document["template"]))
    return {field: layout.box(field) for field in document["fields"]
            if layout.box(field) is not None}


def fits(document):
    """Whether every field of a document has a frame."""
    return len(describe(document)) == len(document["fields"])


def field_names(document):
    return list(document["fields"])
