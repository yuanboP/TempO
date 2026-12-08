"""Single-cask lookups, used by the cellar-floor handheld.

The crew scans a stave stencil and the handheld shows the cask's state.
"""

from .manifest import snapshot
from .states import classify


def cask_state(registry, code, day):
    """The topping state of one cask on cellar day ``day``."""
    return classify(snapshot(registry).record(code), day)


def cask_report(registry, code, day):
    """What the handheld puts on screen for one cask."""
    record = snapshot(registry).record(code)
    return {
        "code": record.code,
        "rack": record.rack,
        "state": classify(record, day),
        "ullage_mm": record.ullage_mm,
    }
