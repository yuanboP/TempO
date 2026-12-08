"""The registry holds the marina's working copy of the berth table."""


class BerthRegistry:
    """A materialised view of the harbour feed."""

    def __init__(self, feed):
        self._feed = feed
        self._by_id = None
        self.generation = 0

    def by_id(self):
        """Return the berth table keyed by berth id."""
        if self._by_id is None:
            self._by_id = {}
            for record in self._feed.fetch_all():
                self._by_id[record.berth_id] = record
            self.generation += 1
        return self._by_id

    def records(self):
        """Return every berth record."""
        return list(self.by_id().values())

    def berths_on(self, pier):
        """Return the berth ids on ``pier``, sorted."""
        return sorted(r.berth_id for r in self.records() if r.pier == pier)

    def invalidate(self):
        """Drop the working copy so the next reader rebuilds it."""
        self._by_id = None
