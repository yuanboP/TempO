"""The press a volume is worked on."""

from . import seal as _seal


class Press:
    """A working press held over one volume.

    The press answers for the fold seal of any gathering of the volume it was
    opened on, and keeps a seal table of what it has already answered.
    """

    def __init__(self, volume):
        self.volume = volume
        self._seals = {}

    def seal(self, gathering_id):
        """The fold seal of the gathering with *gathering_id*."""
        answer = self._seals.get(gathering_id)
        if answer is None:
            answer = _seal.fold_seal(self.volume.gathering(gathering_id))
            self._seals[gathering_id] = answer
        return answer

    def sealed(self):
        """The gathering ids this press has already answered for."""
        return sorted(self._seals)

    def clear(self):
        """Empty the seal table."""
        self._seals.clear()
