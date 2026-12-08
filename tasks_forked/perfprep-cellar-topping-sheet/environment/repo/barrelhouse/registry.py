"""The handle every cellar-floor tool is given."""

from . import manifest as manifest_module


class CaskRegistry(object):
    """Holds the feed and the manifest the floor tools work against."""

    def __init__(self, feed):
        self.feed = feed
        self._manifest = None

    def manifest(self):
        """The registry's manifest."""
        if self._manifest is None:
            self._manifest = manifest_module.snapshot(self)
        return self._manifest

    def invalidate(self):
        """Drop the manifest so the next reader sees the controller again."""
        self._manifest = None
