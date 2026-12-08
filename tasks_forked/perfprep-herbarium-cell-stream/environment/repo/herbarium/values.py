"""Turning the text in a box into the value a slot holds."""

import re

from .errors import CellRejected

_WS = re.compile(r"\s+")
_YEAR = re.compile(r"^\d{4}$")
_MONTH = re.compile(r"^\d{4}-\d{2}$")
_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")

BLANK_MARKS = frozenset({"", "-", "--", "?", "n/a", "na", "illegible", "[blank]"})


def is_blank(raw):
    """True when a box was left empty or struck through."""
    if raw is None:
        return True
    return _WS.sub(" ", str(raw)).strip().casefold() in BLANK_MARKS


def tidy(raw):
    """Collapse the whitespace a scanner sprinkles through a transcription."""
    return _WS.sub(" ", str(raw)).strip()


def coerce_cell(slot, raw):
    """Return the value ``slot`` should hold for the box text ``raw``.

    Blank boxes yield ``None`` for every kind but ``list``, which yields an
    empty tuple so that callers can concatenate without a guard.
    """
    if is_blank(raw):
        return () if slot.kind == "list" else None
    text = tidy(raw)
    if slot.kind == "text":
        return text
    if slot.kind == "integer":
        cleaned = text.replace(",", "").lstrip("#").strip()
        try:
            return int(cleaned)
        except ValueError:
            raise CellRejected(slot.key, raw) from None
    if slot.kind == "date":
        stamp = text.replace("/", "-").replace(".", "-")
        if _DAY.match(stamp) or _MONTH.match(stamp) or _YEAR.match(stamp):
            return stamp
        raise CellRejected(slot.key, raw)
    if slot.kind == "list":
        parts = [tidy(part) for part in text.split(";")]
        return tuple(part for part in parts if part)
    raise CellRejected(slot.key, raw)


def render_cell(slot, value):
    """Render a stored value back into the text a printed label would show."""
    if value is None:
        return ""
    if slot.kind == "list":
        return "; ".join(value)
    return str(value)
