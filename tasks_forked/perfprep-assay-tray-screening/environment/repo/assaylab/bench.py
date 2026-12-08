"""The bench: channels in front of you, one per family you have touched."""

from .channels import Channel
from .profiles import DEFAULT_PROFILE
from .samples import Reading


class Bench:
    """Holds the channels a run needs."""

    def __init__(self, profile=None):
        self.profile = profile or DEFAULT_PROFILE
        self._channels = {}

    def channel_for(self, family):
        channel = self._channels.get(family)
        if channel is None:
            channel = Channel(family, self.profile).calibrate()
            self._channels[family] = channel
        return channel

    def measure(self, sample):
        channel = self.channel_for(sample.family)
        return Reading(sample.code, sample.family, channel.read(sample))

    def families(self):
        return sorted(self._channels)

    def release(self):
        self._channels.clear()

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        self.release()
        return False

    def __repr__(self):
        return "<Bench %s [%s]>" % (self.profile.name, ", ".join(self.families()))
