"""Compiled stock entries."""

from dataclasses import dataclass

from . import layout
from . import stock


@dataclass
class CompiledStock:
    code: str
    material: str
    sheet: layout.Sheet


_COMPILED = {}


def compiled(code):
    """The compiled entry for a stock code."""
    entry = _COMPILED.get(code)
    if entry is None:
        item = stock.get(code)
        entry = CompiledStock(
            code=item.code,
            material=item.material,
            sheet=layout.parse_sheet(item.source),
        )
        _COMPILED[code] = entry
    return entry


def clear():
    """Drop every compiled entry."""
    _COMPILED.clear()
