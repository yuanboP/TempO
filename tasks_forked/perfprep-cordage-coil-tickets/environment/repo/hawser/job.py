"""A closing-floor job: one spec, one bay, one shift."""

from __future__ import annotations

from hawser.specs import CordSpec


class LayJob:
    def __init__(self, spec: CordSpec, bay: str, shift: str) -> None:
        if not bay:
            raise ValueError("bay is required")
        if shift not in ("day", "swing", "night"):
            raise ValueError(f"unknown shift {shift!r}")
        self.spec = spec
        self.bay = bay
        self.shift = shift
        self._program = None
