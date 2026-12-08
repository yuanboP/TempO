"""quarto -- fold-seal bookkeeping for hand-bound volumes."""

from .model import Leaf, Gathering, Volume
from .seal import fold_seal
from .press import Press
from .registry import gathering_ids, leaves_of, seal_of
from .collation import collate, divergent, signature_index
from .report import binding_report
from .stamps import Stamp, mark_for, stamp_text
from .errors import UnknownGathering

__all__ = [
    "Leaf",
    "Gathering",
    "Volume",
    "fold_seal",
    "Press",
    "gathering_ids",
    "leaves_of",
    "seal_of",
    "collate",
    "divergent",
    "signature_index",
    "binding_report",
    "Stamp",
    "mark_for",
    "stamp_text",
    "UnknownGathering",
]
