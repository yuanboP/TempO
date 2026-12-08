"""The draft: threading, tie-up and treadling for one length of cloth."""

from . import compiler


class Draft:
    """A weaving draft.

    ``threading`` gives the shaft each warp end is heddled on, front to back.
    ``tie_up`` gives, for each treadle, the shafts that treadle raises.
    ``treadling`` gives the treadle pressed for each pick, in weaving order.
    """

    def __init__(self, name, threading, tie_up, treadling, shafts=None):
        self.name = name
        self.threading = tuple(threading)
        self.tie_up = tuple(frozenset(t) for t in tie_up)
        self.treadling = tuple(treadling)
        if shafts is None:
            shafts = max(self.threading) + 1 if self.threading else 0
        self.shafts = shafts
        self._program = None

    def shed(self):
        if self._program is None:
            self._program = compiler.compile_shed(self)
        return self._program

    def ends(self):
        return len(self.threading)

    def picks(self):
        return len(self.treadling)

    def treadles(self):
        return len(self.tie_up)

    def with_floating_selvedge(self, lifted):
        """A draft carrying one extra edge end on each side of the warp.

        The edge ends sit on a shaft of their own, tied to every treadle when
        ``lifted`` is true and to none of them otherwise.
        """
        shaft = self.shafts
        threading = (shaft,) + self.threading + (shaft,)
        if lifted:
            tie_up = tuple(t | {shaft} for t in self.tie_up)
        else:
            tie_up = self.tie_up
        return Draft(self.name, threading, tie_up, self.treadling, shafts=shaft + 1)

    def rethreaded(self, threading):
        """The same tie-up and treadling over a different threading."""
        return Draft(self.name, threading, self.tie_up, self.treadling)

    def retreadled(self, treadling):
        """The same threading and tie-up woven in a different order."""
        return Draft(self.name, self.threading, self.tie_up, treadling,
                     shafts=self.shafts)

    def __repr__(self):
        return "<Draft %r %d ends x %d picks on %d shafts>" % (
            self.name, self.ends(), self.picks(), self.shafts)
