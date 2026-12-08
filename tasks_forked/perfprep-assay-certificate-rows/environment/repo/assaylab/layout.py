"""Channel layouts: the ordered shape of a batch of readings."""

from dataclasses import dataclass, field

from .codes import canonical_code


class UnknownChannel(KeyError):
    """A code that the layout does not carry."""

    def __str__(self):
        return str(self.args[0]) if self.args else ""


@dataclass(frozen=True)
class Channel:
    """One analyte column of a batch."""

    code: str
    unit: str
    factor: float = 1.0
    decimals: int = 2
    aliases: tuple = ()

    def label(self):
        return "%s (%s)" % (self.code, self.unit)


class Layout:
    """An ordered set of channels shared by every reading in a batch."""

    def __init__(self, channels, name="layout"):
        self.channels = tuple(channels)
        self.name = name

    def __len__(self):
        return len(self.channels)

    def __repr__(self):
        return "Layout(%r, %d channels)" % (self.name, len(self.channels))

    def ordinals(self):
        """Position of every channel, keyed by canonical code and alias."""
        table = {}
        for pos, channel in enumerate(self.channels):
            table[canonical_code(channel.code)] = pos
            for alias in channel.aliases:
                table.setdefault(canonical_code(alias), pos)
        return table

    def position_of(self, code):
        """Position of the channel named by ``code``."""
        try:
            return self.ordinals()[canonical_code(code)]
        except KeyError:
            raise UnknownChannel(code) from None

    def channel_for(self, code):
        """The channel named by ``code``."""
        return self.channels[self.position_of(code)]

    def codes(self):
        return [channel.code for channel in self.channels]

    def with_channel(self, channel):
        return Layout(self.channels + (channel,), self.name)
