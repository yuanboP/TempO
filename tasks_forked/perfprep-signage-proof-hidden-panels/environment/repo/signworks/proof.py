"""Proofs: one-off checks run before a sheet is sent to the cutter."""

import hashlib

from . import catalog
from . import grammar
from .render import render_panels


def proof_fragment(text, values):
    """Render stencil text handed in by the caller, without filing it."""
    tree = grammar.parse_stencil(text)
    return render_panels(tree.panels, values)


def fragment_slots(text):
    """Slots referenced by caller-supplied stencil text."""
    return grammar.slot_names(grammar.parse_stencil(text))


def source_digest(sheet_name):
    """A short digest of the filed source, printed on the proof header."""
    body = catalog.stencil_source(sheet_name).encode("utf-8")
    return hashlib.sha1(body).hexdigest()[:12]
