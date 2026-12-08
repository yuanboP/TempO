"""The object the rest of the estate software talks to."""

from .link import connect
from .pool import LinkPool
from .readings import ZoneReading, ZoneSample


class Controller:
    """Drives and samples individual zones."""

    def __init__(self, registry, pool=None):
        self._registry = registry
        self._pool = LinkPool(registry) if pool is None else pool

    @property
    def registry(self):
        return self._registry

    @property
    def pool(self):
        return self._pool

    def link_to(self, manifold_id):
        """Return a link to the manifold that *manifold_id* names."""
        return connect(self._registry.manifold(manifold_id))

    def self_test(self, manifold_id):
        """Walk every tap on a manifold and report the taps that answer."""
        link = self.link_to(manifold_id)
        try:
            answered = []
            for tap in range(1, link.manifold.taps + 1):
                if link.sample(tap) is not None:
                    answered.append(tap)
            return answered
        finally:
            link.close()

    def probe(self, zone_id):
        """One off reading taken by hand from the panel in the potting shed."""
        zone = self._registry.zone(zone_id)
        link = self.link_to(zone.manifold)
        try:
            return ZoneSample(zone.zone_id, link.sample(zone.tap))
        finally:
            link.close()

    def sample_zone(self, zone_id):
        """Current moisture at *zone_id*."""
        zone = self._registry.zone(zone_id)
        with self._pool.lease(zone.manifold) as link:
            return ZoneSample(zone.zone_id, link.sample(zone.tap))

    def zone_reading(self, zone_id):
        """Moisture and valve position at *zone_id*."""
        zone = self._registry.zone(zone_id)
        with self._pool.lease(zone.manifold) as link:
            return ZoneReading(
                zone.zone_id, zone.tap, link.sample(zone.tap), link.position(zone.tap)
            )

    def open_zone(self, zone_id, position=100):
        zone = self._registry.zone(zone_id)
        with self._pool.lease(zone.manifold) as link:
            return link.drive(zone.tap, position)

    def close_zone(self, zone_id):
        zone = self._registry.zone(zone_id)
        with self._pool.lease(zone.manifold) as link:
            return link.drive(zone.tap, 0)

    def shutdown(self):
        self._pool.shutdown()
