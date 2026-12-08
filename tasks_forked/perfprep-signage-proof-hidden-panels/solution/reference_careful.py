"""Careful reference: apply the proof_sign feature to signworks/proof.py."""

import io
import os

TARGET = os.path.join("signworks", "proof.py")

CONTENT = '''"""Proofs: one-off checks run before a sheet is sent to the cutter."""

import hashlib

from . import catalog
from . import grammar
from .errors import UnknownPanel
from .prepared import prepared_sheet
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


def proof_sign(sheet_name, values, hide=()):
    """Render ``sheet_name`` with the panels named in ``hide`` left out."""
    revision = catalog.revision(sheet_name)
    sheet = prepared_sheet(sheet_name, revision)
    panels = sheet.tree.panels
    hidden = set(hide)
    known = set(panel.name for panel in panels)
    for name in sorted(hidden):
        if name not in known:
            raise UnknownPanel(name)
    kept = [panel for panel in panels if panel.name not in hidden]
    return render_panels(kept, values)
'''

with io.open(TARGET, "w", encoding="utf-8") as handle:
    handle.write(CONTENT)
print("wrote %s" % TARGET)
