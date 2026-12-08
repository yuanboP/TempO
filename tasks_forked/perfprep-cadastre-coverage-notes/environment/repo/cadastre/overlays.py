"""Zoning overlays and the index the review desk queries."""

from __future__ import annotations

from dataclasses import dataclass

from . import masks


class UnknownOverlay(KeyError):
    """Raised when a rule id is not on the register."""


@dataclass(frozen=True)
class Overlay:
    rule_id: str
    title: str
    pattern: str
    tier: int


@dataclass(frozen=True)
class Tally:
    rule_id: str
    inside: int
    outside: int


class ZoningIndex:
    """The overlay register, ready to be asked about parcels."""

    def __init__(self, overlays):
        self._overlays = {}
        for overlay in overlays:
            if overlay.rule_id in self._overlays:
                raise ValueError("duplicate rule id %r" % (overlay.rule_id,))
            self._overlays[overlay.rule_id] = overlay
        self._compiled = {}

    def __len__(self) -> int:
        return len(self._overlays)

    def rule_ids(self) -> list[str]:
        return list(self._overlays)

    def overlay(self, rule_id: str) -> Overlay:
        try:
            return self._overlays[rule_id]
        except KeyError:
            raise UnknownOverlay(rule_id) from None

    def mask_for(self, rule_id: str) -> masks.Mask:
        """The mask this overlay's pattern writes out to."""
        mask = self._compiled.get(rule_id)
        if mask is None:
            mask = masks.build_mask(self.overlay(rule_id).pattern)
            self._compiled[rule_id] = mask
        return mask

    def covers(self, rule_id: str, code: str) -> bool:
        return self.mask_for(rule_id).covers(code)

    def parcels_in_overlay(self, rule_id, parcels) -> list:
        mask = self.mask_for(rule_id)
        return [parcel for parcel in parcels if mask.covers(parcel.code)]

    def parcels_outside_overlay(self, rule_id, parcels) -> list:
        mask = self.mask_for(rule_id)
        return [parcel for parcel in parcels if not mask.covers(parcel.code)]

    def tally(self, rule_id, parcels) -> Tally:
        mask = self.mask_for(rule_id)
        inside = 0
        for parcel in parcels:
            if mask.covers(parcel.code):
                inside += 1
        return Tally(rule_id=rule_id, inside=inside, outside=len(parcels) - inside)

    def area_under_overlay(self, rule_id, parcels) -> int:
        mask = self.mask_for(rule_id)
        total = 0
        for parcel in parcels:
            if mask.covers(parcel.code):
                total += parcel.area_m2
        return total

    def tiers_for(self, code: str) -> list[int]:
        found = []
        for rule_id in self._overlays:
            mask = self.mask_for(rule_id)
            if mask.covers(code):
                found.append(self._overlays[rule_id].tier)
        return sorted(set(found))


def register_from_rows(rows) -> ZoningIndex:
    """Build an index from ``(rule_id, title, pattern, tier)`` rows."""
    overlays = [
        Overlay(rule_id=r[0], title=r[1], pattern=r[2], tier=int(r[3])) for r in rows
    ]
    return ZoningIndex(overlays)
