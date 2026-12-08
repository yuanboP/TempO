"""Local view of the vault, filled from the terminal snapshot."""


class VaultMirror:
    """Hands out chamber and lot records taken from the controller snapshot.

    The mirror fills itself on first use and holds what it was given until
    :meth:`invalidate` is called.
    """

    def __init__(self, terminal):
        self._terminal = terminal
        self._chambers = None
        self._lots = None

    def _fill(self):
        if self._chambers is None:
            chambers, lots = self._terminal.snapshot()
            self._chambers = chambers
            self._lots = lots

    def filled(self):
        """True once the mirror holds a snapshot."""
        return self._chambers is not None

    def chambers(self):
        """Every chamber the vault declares, in controller order."""
        self._fill()
        return list(self._chambers)

    def lots(self):
        """Every lot in the vault, in controller order."""
        self._fill()
        return list(self._lots)

    def chamber(self, code):
        """The chamber record for `code`."""
        for chamber in self.chambers():
            if chamber.code == code:
                return chamber
        raise KeyError(code)

    def invalidate(self):
        """Drop what the mirror holds so the next read fills it again."""
        self._chambers = None
        self._lots = None
