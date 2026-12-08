"""The lab holds the registered deposits and the lattices built from them."""

from . import envelopes
from .errors import UnknownDeposit


class Lab:
    """Registry of deposits plus the envelopes assembled against them."""

    def __init__(self, deposits=()):
        self._deposits = {}
        self._envelopes = {}
        for deposit in deposits:
            self.register(deposit)

    def register(self, deposit):
        self._deposits[deposit.deposit_id] = deposit
        stale = [key for key in self._envelopes if key[0] == deposit.deposit_id]
        for key in stale:
            del self._envelopes[key]
        return deposit

    def deposit(self, deposit_id):
        try:
            return self._deposits[deposit_id]
        except KeyError:
            raise UnknownDeposit(deposit_id)

    def deposit_ids(self):
        return tuple(sorted(self._deposits))

    def envelope(self, key):
        """Envelope for an `envelope_key(deposit_id, method)` pair."""
        found = self._envelopes.get(key)
        if found is None:
            deposit_id, method = key
            found = envelopes.compile_envelope(self.deposit(deposit_id), method)
            self._envelopes[key] = found
        return found
