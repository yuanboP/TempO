"""Punching a draft into cards."""

from dataclasses import dataclass

from . import blocks, span


@dataclass
class Card:
    """A punched card: a motif placed at a warp column."""

    name: str
    column: int
    width: int


def punch(draft):
    """Every motif placement in the draft, left to right."""
    table = span.SpanTable(draft.root)
    out = []
    _emit(draft.root, 0, table, out)
    out.sort(key=lambda card: card.column)
    return out


def _emit(block, column, table, out):
    if isinstance(block, blocks.Motif):
        out.append(Card(block.name, column, len(block.threads)))
        return
    if isinstance(block, blocks.Band):
        for part in block.parts:
            _emit(part, column, table, out)
            column += table.of(part)
        return
    if isinstance(block, blocks.Repeat):
        step = table.of(block.child)
        for index in range(block.times):
            _emit(block.child, column + index * step, table, out)
        return
    if isinstance(block, blocks.Mirror):
        step = table.of(block.child)
        _emit(block.child, column, table, out)
        _emit(block.child, column + step, table, out)
        return
    raise TypeError("not a block: %r" % (block,))


def columns(draft):
    """The warp columns that carry a motif."""
    return sorted({card.column for card in punch(draft)})
