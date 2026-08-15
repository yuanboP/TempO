"""Single-block rendering."""

from docsmith.html import emit_block
from docsmith.parser import parse


def render_block(source, index):
    """Render the block at ``index`` of ``source`` as HTML."""
    doc = parse(source)
    if not 0 <= index < len(doc.blocks):
        raise IndexError(
            "block %d out of range for a page with %d blocks"
            % (index, len(doc.blocks)))
    return emit_block(doc.blocks[index])
