"""Compile a draft into a stack of punched cards."""

from .cards import CardRow, Cardstack
from .metrics import EndsTable, ends_of
from .motif import Band, Pick, Repeat


class Pass:
    """State carried through a single compilation of a draft."""

    def __init__(self, draft, table):
        self.draft = draft
        self._table = table

    def ends(self, block):
        return self._table.of(block)

    def loom_width(self):
        return self.draft.loom_width


def _card_row(block, shaft, offset):
    return CardRow(
        tag=block.tag,
        shaft=shaft,
        offset=offset,
        shafts=tuple(getattr(block, "shafts", ())),
    )


def _emit(block, ctx, rows, shaft, offset):
    if isinstance(block, Pick):
        rows.append(_card_row(block, shaft, offset))
        return
    if isinstance(block, Band):
        rows.append(_card_row(block, shaft, offset))
        cursor = offset
        for child in block.children:
            _emit(child, ctx, rows, shaft, cursor)
            cursor += ctx.ends(child)
        return
    if isinstance(block, Repeat):
        stride = ctx.ends(block.child)
        for i in range(block.count):
            _emit(block.child, ctx, rows, shaft + i, offset + i * stride)
        return
    raise TypeError("unknown block %r" % (block,))


def compile_draft(draft):
    """Turn ``draft`` into a :class:`Cardstack`."""
    table = EndsTable.build(draft.root)
    ctx = Pass(draft, table)
    rows = []
    _emit(draft.root, ctx, rows, 0, 0)
    return Cardstack(name=draft.name, warp_ends=ends_of(draft.root), rows=rows)
