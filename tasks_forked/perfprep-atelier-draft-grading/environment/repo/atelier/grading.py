"""Measurement sheets for the cutting room."""

from .blocks import BlockError, intern, lookup
from .compiler import load_block


def grade_size(block_id, size):
    """The finished points for one size of a registered block."""
    grader = load_block(block_id)
    return grader.measurements(size)


def grade_run(block_id, sizes=None):
    """Rows for the whole run of a registered block, or for a chosen subset."""
    grader = load_block(block_id)
    wanted = list(sizes) if sizes is not None else grader.sizes()
    rows = []
    for size in wanted:
        rows.append({"size": str(size), "points": grader.measurements(size)})
    return rows


def sheet_for(block_id):
    """A printable sheet: the run of a block plus the size it is anchored on."""
    grader = load_block(block_id)
    return {
        "block": str(block_id),
        "anchor": grader.anchor,
        "run": grade_run(block_id),
    }


def import_submission(payload, sizes=None):
    """Grade a block sent in by an outside workroom."""
    block_id = intern(payload)
    return grade_run(block_id, sizes)


def anchor_of(block_id):
    """The size a registered block is graded from."""
    return lookup(block_id)["anchor"]


def carries(block_id, size):
    """Whether a registered block carries a size."""
    try:
        grade_size(block_id, size)
    except BlockError:
        return False
    return True
