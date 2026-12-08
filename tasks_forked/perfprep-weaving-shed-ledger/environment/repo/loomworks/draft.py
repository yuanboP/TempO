"""Pattern drafts.

A draft is the three-part description a weaver writes down before dressing a
loom: which shaft each warp end is threaded through, which shafts each treadle
lifts, and the order the treadles are pressed in.
"""


class DraftError(ValueError):
    """Raised when a draft does not describe a loom that can be dressed."""


class Draft(object):
    def __init__(self, name, shafts, threading, tieup, treadling):
        self.name = name
        self.shafts = int(shafts)
        self.threading = tuple(int(s) for s in threading)
        self.tieup = tuple(tuple(sorted(set(int(s) for s in row))) for row in tieup)
        self.treadling = tuple(int(t) for t in treadling)
        self._check()

    def _check(self):
        if self.shafts < 2:
            raise DraftError("a draft needs at least two shafts")
        if not self.threading:
            raise DraftError("a draft needs at least one warp end")
        if not self.tieup:
            raise DraftError("a draft needs at least one treadle")
        if not self.treadling:
            raise DraftError("a draft needs at least one pick")
        for end, shaft in enumerate(self.threading):
            if not 0 <= shaft < self.shafts:
                raise DraftError(
                    "end %d threaded on shaft %d, loom has %d"
                    % (end, shaft, self.shafts)
                )
        for treadle, row in enumerate(self.tieup):
            if not row:
                raise DraftError("treadle %d lifts nothing" % treadle)
            for shaft in row:
                if not 0 <= shaft < self.shafts:
                    raise DraftError(
                        "treadle %d tied to shaft %d, loom has %d"
                        % (treadle, shaft, self.shafts)
                    )
        for pick, treadle in enumerate(self.treadling):
            if not 0 <= treadle < len(self.tieup):
                raise DraftError(
                    "pick %d presses treadle %d, tie-up has %d"
                    % (pick, treadle, len(self.tieup))
                )

    @property
    def ends(self):
        return len(self.threading)

    @property
    def picks(self):
        return len(self.treadling)

    def fingerprint(self):
        return (self.shafts, self.threading, self.tieup, self.treadling)

    def repeat(self, times):
        return Draft(
            self.name,
            self.shafts,
            self.threading,
            self.tieup,
            self.treadling * int(times),
        )

    def __repr__(self):
        return "<Draft %s %d shafts, %d ends, %d picks>" % (
            self.name,
            self.shafts,
            self.ends,
            self.picks,
        )
