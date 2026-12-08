"""A small toolkit for transcribing herbarium specimen sheets."""

from .errors import (
    CaptionClash,
    CellRejected,
    HerbariumError,
    SheetConflict,
    UnknownCaption,
)
from .schema import SheetSchema, Slot, fold_caption, resolve_caption
from .transcribe import blank_record, plan_transcription, transcribe_sheet
from .values import coerce_cell, is_blank, render_cell

__all__ = [
    "CaptionClash",
    "CellRejected",
    "HerbariumError",
    "SheetConflict",
    "SheetSchema",
    "Slot",
    "UnknownCaption",
    "blank_record",
    "coerce_cell",
    "fold_caption",
    "is_blank",
    "plan_transcription",
    "render_cell",
    "resolve_caption",
    "transcribe_sheet",
]

__version__ = "0.6.2"
