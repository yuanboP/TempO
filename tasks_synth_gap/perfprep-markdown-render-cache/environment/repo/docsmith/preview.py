"""Live-preview support for the docsmith editor."""

from docsmith.blocks import render_block
from docsmith.parser import split_blocks


def changed_blocks(old_source, new_source):
    """Indices of blocks whose raw text differs between two revisions."""
    old = split_blocks(old_source)
    new = split_blocks(new_source)
    return [i for i, chunk in enumerate(new)
            if i >= len(old) or old[i] != chunk]


def preview_patch(source, index):
    """Build the patch payload for one edited block."""
    return {"block": index, "html": render_block(source, index)}
