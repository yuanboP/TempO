"""Turning a block spec into a graded measurement table."""

from . import blocks

RELAX_PASSES = 240
RELAX_PULL = 0.0025


class Grader:
    """A graded block: every size in the run with its finished points."""

    def __init__(self, anchor, order, table):
        self.anchor = anchor
        self._order = list(order)
        self._table = table

    def sizes(self):
        return list(self._order)

    def measurements(self, size):
        try:
            row = self._table[str(size)]
        except KeyError:
            raise blocks.BlockError("the block does not carry size " + repr(size))
        return dict(row)

    def __repr__(self):
        return "<Grader anchor=%s sizes=%d>" % (self.anchor, len(self._order))


def _relax(row):
    """Settle the points of one size against each other until they stop moving."""
    keys = list(row)
    for _ in range(RELAX_PASSES):
        mean = sum(row[key] for key in keys) / len(keys)
        for key in keys:
            row[key] = row[key] + (mean - row[key]) * RELAX_PULL
    return row


def compile_block(spec):
    """Grade a spec into a Grader."""
    norm = blocks.normalise(spec)
    order = norm["sizes"]
    anchor_at = order.index(norm["anchor"])
    table = {}
    for position, size in enumerate(order):
        offset = position - anchor_at
        row = {}
        for point in blocks.POINTS:
            row[point] = norm["base"][point] + norm["steps"][point] * offset + norm["ease"]
        row = _relax(row)
        table[size] = {point: round(value, 4) for point, value in row.items()}
    return Grader(norm["anchor"], order, table)


_GRADED = {}


def load_block(block_id):
    """The Grader for a registered block."""
    block_id = str(block_id)
    grader = _GRADED.get(block_id)
    if grader is None:
        grader = compile_block(blocks.lookup(block_id))
        _GRADED[block_id] = grader
    return grader


def drop(block_id):
    """Forget the Grader held for a block id."""
    _GRADED.pop(str(block_id), None)
