
"""The client."""


class Missing(KeyError):
    """Raised when a key is absent and no default was given."""


_UNSET = object()


class Client:
    """Reads values out of the store."""

    def __init__(self, transport):
        self.transport = transport

    def get(self, key, default=_UNSET):
        """Fetch one key."""
        found = self.transport.fetch([key])
        if key in found:
            return found[key]
        if default is _UNSET:
            raise Missing(key)
        return default

    def exists(self, key):
        return bool(self.transport.fetch([key]))
