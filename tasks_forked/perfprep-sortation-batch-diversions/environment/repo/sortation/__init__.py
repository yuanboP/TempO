"""sortation -- destination masks, chutes and sort plans for a parcel sorter."""

from .masks import MaskError, Matcher, compile_mask, mask_matches, most_specific
from .chutes import Chute
from .parcels import Parcel, from_scan
from .rules import Diversion, explain_diversions, targets
from .plan import SortPlan
from .manifest import load_plan, dump_plan
from .audit import unreachable_chutes, shadowed_chutes, narrowest_mask

__all__ = [
    "MaskError",
    "Matcher",
    "compile_mask",
    "mask_matches",
    "most_specific",
    "Chute",
    "Parcel",
    "from_scan",
    "Diversion",
    "explain_diversions",
    "targets",
    "SortPlan",
    "load_plan",
    "dump_plan",
    "unreachable_chutes",
    "shadowed_chutes",
    "narrowest_mask",
]
