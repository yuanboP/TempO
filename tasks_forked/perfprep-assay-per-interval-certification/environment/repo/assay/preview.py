"""Ad hoc previews for deposits that are not registered with a lab yet."""

from .envelopes import envelope_of


def preview_cutoffs(deposit, method, depths):
    """Cutoff at each depth for a loose deposit record."""
    envelope = envelope_of(deposit, method)
    return tuple((depth, envelope.band(depth)[0]) for depth in depths)


def preview_channels(deposit, method, depth_m):
    """Channel ceilings at one depth for a loose deposit record."""
    envelope = envelope_of(deposit, method)
    return {
        channel: envelope.channel_limit(depth_m, channel)
        for channel in envelope.channels
    }
