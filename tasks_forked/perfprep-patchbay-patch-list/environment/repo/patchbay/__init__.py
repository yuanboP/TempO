"""patchbay -- model a modular rack and the cables strung across it."""

from .errors import DuplicateLabel, PatchbayError, UnknownJack
from .rack import Jack, JackRef, Module, Rack, normalize_label
from .routing import Cable, ResolvedCable, double_driven, resolve_cables, signal_faults, trace_chain
from .tables import build_jack_table, forget, jack_table

__all__ = [
    "Cable",
    "DuplicateLabel",
    "Jack",
    "JackRef",
    "Module",
    "PatchbayError",
    "Rack",
    "ResolvedCable",
    "UnknownJack",
    "build_jack_table",
    "double_driven",
    "forget",
    "jack_table",
    "normalize_label",
    "resolve_cables",
    "signal_faults",
    "trace_chain",
]
