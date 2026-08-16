
"""The courier."""

from .transport import Transport


class Unavailable(KeyError):
    """Raised when a parcel code is not held by any depot."""


class Session:
    """A gather session: fetches enqueue, and go out together when it closes."""

    def __init__(self, courier):
        self.courier = courier
        self.wanted = []
        self.result = {}

    def want(self, code):
        if code not in self.wanted:
            self.wanted.append(code)
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        if self.wanted:
            self.result = self.courier.transport.dispatch(self.wanted)
        self.courier.session = None
        return False


class Courier:
    """Fetches parcels, one at a time or a session at a time."""

    def __init__(self, transport=None):
        self.transport = transport or Transport()
        self.session = None

    def fetch(self, code):
        """Fetch one parcel."""
        found = self.transport.dispatch([code])
        if code not in found:
            raise Unavailable(code)
        return found[code]

    def gather(self):
        """Open a session in which fetches are collected and sent together."""
        self.session = Session(self)
        return self.session

    def holds(self, code):
        return code in self.transport.parcels
