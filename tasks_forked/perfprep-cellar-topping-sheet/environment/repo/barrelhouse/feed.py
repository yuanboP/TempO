"""Transport between the cellar controller and this package.

The controller exposes one call, ``read_rows``, which hands back the whole cask
manifest as plain dictionaries.  :class:`ManifestFeed` turns those rows into
:class:`CaskRecord` objects.
"""


class CaskRecord(object):
    """One cask as the cellar controller sees it."""

    __slots__ = ("code", "vintage", "litres", "ullage_mm", "last_topped_day", "rack")

    def __init__(self, code, vintage, litres, ullage_mm, last_topped_day, rack):
        self.code = code
        self.vintage = vintage
        self.litres = litres
        self.ullage_mm = ullage_mm
        self.last_topped_day = last_topped_day
        self.rack = rack

    def __repr__(self):
        return "CaskRecord(%r, rack=%r, ullage_mm=%r)" % (
            self.code,
            self.rack,
            self.ullage_mm,
        )


class DictController(object):
    """A controller backed by rows held in memory.

    Deployments talk to the real floor controller; the bench harness and the
    tests use this one.
    """

    def __init__(self, rows):
        self._rows = [dict(row) for row in rows]

    def read_rows(self):
        return [dict(row) for row in self._rows]


class ManifestFeed(object):
    """Pulls the cask manifest off a cellar controller."""

    def __init__(self, controller):
        self._controller = controller

    @property
    def controller(self):
        return self._controller

    def pull(self):
        """Return every cask the controller currently reports."""
        return [CaskRecord(**row) for row in self._controller.read_rows()]
