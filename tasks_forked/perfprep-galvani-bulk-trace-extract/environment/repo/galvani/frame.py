
"""Trace frames."""


class MissingChannel(KeyError):
    """Raised when a frame carries no entry for a channel."""


class Frame:
    """One captured frame: an ordered list of (channel, value) entries."""

    def __init__(self, entries):
        self.entries = list(entries)
        self._by_channel = {}
        for channel, value in self.entries:
            self._by_channel.setdefault(channel, []).append(value)

    def channel(self, name):
        """Every value recorded for a channel."""
        try:
            return list(self._by_channel[name])
        except KeyError:
            raise MissingChannel(name) from None

    def has(self, name):
        return name in self._by_channel

    def channels(self):
        return list(self._by_channel)

    def walk(self):
        """Every entry, in capture order."""
        for entry in self.entries:
            yield entry

    def __len__(self):
        return len(self.entries)
