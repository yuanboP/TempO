"""Turn published fragments into the profile the bench actually works with."""

from . import specstore


class Channel(object):
    """One measured channel of an instrument model."""

    __slots__ = ("name", "unit", "nominal", "band", "revision")

    def __init__(self, name, unit, nominal, band, revision):
        self.name = name
        self.unit = unit
        self.nominal = nominal
        self.band = band
        self.revision = revision

    def __repr__(self):
        return "Channel(%r, %r, %r, %r, %r)" % (
            self.name,
            self.unit,
            self.nominal,
            self.band,
            self.revision,
        )

    def __eq__(self, other):
        if not isinstance(other, Channel):
            return NotImplemented
        return all(
            getattr(self, slot) == getattr(other, slot) for slot in self.__slots__
        )


class Profile(object):
    """The settled specification for one instrument model."""

    __slots__ = ("model_id", "channels", "revision")

    def __init__(self, model_id, channels, revision):
        self.model_id = model_id
        self.channels = channels
        self.revision = revision

    def channel_names(self):
        return sorted(self.channels)

    def __repr__(self):
        return "Profile(%r, rev=%r, channels=%r)" % (
            self.model_id,
            self.revision,
            self.channel_names(),
        )


def assemble_profile(model_id):
    """Settle every published fragment for ``model_id`` into a :class:`Profile`.

    Fragments arrive in publication order; for each channel the highest
    revision restatement is the one that survives.
    """
    fragments = specstore.fetch_fragments(model_id)

    settled = {}
    for fragment in sorted(fragments, key=lambda f: (f["channel"], f["revision"])):
        settled[fragment["channel"]] = fragment

    channels = {}
    for name in sorted(settled):
        fragment = settled[name]
        channels[name] = Channel(
            name=name,
            unit=fragment["unit"],
            nominal=fragment["nominal"],
            band=fragment["band"],
            revision=fragment["revision"],
        )

    revision = max([c.revision for c in channels.values()] or [0])
    return Profile(model_id=model_id, channels=channels, revision=revision)


def tolerance_for(model_id, channel):
    """Return the accepted band for one channel of ``model_id``."""
    channels = assemble_profile(model_id).channels
    if channel not in channels:
        return None
    return channels[channel].band


def nominal_for(model_id, channel):
    """Return the nominal value for one channel of ``model_id``."""
    channels = assemble_profile(model_id).channels
    if channel not in channels:
        return None
    return channels[channel].nominal
