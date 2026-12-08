"""Static description of the estate: manifolds, beds and the zones between."""

from dataclasses import dataclass


class UnknownManifold(KeyError):
    """No manifold is registered under that id."""


class UnknownBed(KeyError):
    """No bed is registered under that id."""


class UnknownZone(KeyError):
    """No zone is registered under that id."""


MIN_FIRMWARE = 40


@dataclass(frozen=True)
class Manifold:
    """A valve block sitting at the head of one or more beds."""

    manifold_id: str
    address: str
    firmware: int
    taps: int


@dataclass(frozen=True)
class Bed:
    """A planted bed the staff walk as a unit."""

    bed_id: str
    name: str
    aspect: str


@dataclass(frozen=True)
class Zone:
    """One tap on one manifold, serving one part of one bed."""

    zone_id: str
    bed: str
    manifold: str
    tap: int
    state: str = "active"


class Registry:
    """Lookup over the estate description."""

    def __init__(self, manifolds, beds, zones):
        self._manifolds = {m.manifold_id: m for m in manifolds}
        self._beds = {b.bed_id: b for b in beds}
        self._zones = {}
        self._by_bed = {}
        for zone in zones:
            if zone.bed not in self._beds:
                raise UnknownBed(zone.bed)
            if zone.manifold not in self._manifolds:
                raise UnknownManifold(zone.manifold)
            self._zones[zone.zone_id] = zone
            self._by_bed.setdefault(zone.bed, []).append(zone)

    def manifold(self, manifold_id):
        try:
            return self._manifolds[manifold_id]
        except KeyError:
            raise UnknownManifold(manifold_id) from None

    def bed(self, bed_id):
        try:
            return self._beds[bed_id]
        except KeyError:
            raise UnknownBed(bed_id) from None

    def zone(self, zone_id):
        try:
            return self._zones[zone_id]
        except KeyError:
            raise UnknownZone(zone_id) from None

    def zones_in(self, bed_id):
        """Every zone wired to *bed_id*, in the order the estate file lists it."""
        self.bed(bed_id)
        return tuple(self._by_bed.get(bed_id, ()))

    def manifold_ids(self):
        return tuple(self._manifolds)

    def bed_ids(self):
        return tuple(self._beds)
