"""Concentrator link to the field bus.

A concentrator holds the radio channel open for the duration of one poll and
hands back one reply per frame it was given, in whatever order the meters
answered.
"""


class BusError(Exception):
    """Raised when the field bus rejects a payload."""


class Frame(object):
    __slots__ = ("kind", "target", "arg")

    def __init__(self, kind, target, arg=None):
        self.kind = kind
        self.target = target
        self.arg = arg

    def __repr__(self):
        return "Frame(%r, %r)" % (self.kind, self.target)


class Reply(object):
    __slots__ = ("target", "ok", "value")

    def __init__(self, target, ok, value):
        self.target = target
        self.ok = ok
        self.value = value

    def __repr__(self):
        return "Reply(%r, ok=%r, value=%r)" % (self.target, self.ok, self.value)


class Concentrator(object):
    """Wraps a field bus and turns frames into replies."""

    def __init__(self, bus, tag="cc-1"):
        self._bus = bus
        self.tag = tag

    def poll(self, frames):
        frames = list(frames)
        if not frames:
            return []
        payload = [(f.kind, f.target, f.arg) for f in frames]
        raw = self._bus.exchange(payload)
        if len(raw) != len(payload):
            raise BusError("short reply from %s" % self.tag)
        return [Reply(target, ok, value) for (target, ok, value) in raw]

    def __repr__(self):
        return "Concentrator(%r)" % (self.tag,)
