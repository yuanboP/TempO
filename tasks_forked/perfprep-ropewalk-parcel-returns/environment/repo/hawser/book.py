from . import whirl
from .types import Payload, Yarn, check_lay


class LayBook:
    def __init__(self, lay="right"):
        self.lay = check_lay(lay)
        self._yarns = []

    def add(self, yarn):
        if not isinstance(yarn, Yarn):
            raise TypeError("LayBook.add expects a Yarn")
        self._yarns.append(yarn)
        return self

    def waiting(self):
        return tuple(self._yarns)

    def close(self):
        if not self._yarns:
            return []
        payload = Payload(yarns=tuple(self._yarns), lay=self.lay)
        tickets = whirl.engage(payload)
        self._yarns = []
        return tickets
