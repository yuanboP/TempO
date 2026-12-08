"""The bench: the instruments this run is allowed to touch."""

from .link import UnknownInstrument, open_link, wired_codes


class Bench:
    """The instruments a run has wired up, keyed by code."""

    def __init__(self, codes=None):
        self._links = {}
        self._allowed = tuple(codes) if codes is not None else None

    def link_for(self, code):
        """The line to ``code`` as this bench holds it."""
        if self._allowed is not None and code not in self._allowed:
            raise UnknownInstrument(code)
        link = self._links.get(code)
        if link is None:
            link = open_link(code)
            self._links[code] = link
        return link

    def wired(self):
        if self._allowed is not None:
            return tuple(self._allowed)
        return tuple(wired_codes())

    def drop(self, code):
        """Forget a line, so the next use picks the instrument up again."""
        self._links.pop(code, None)

    def __contains__(self, code):
        return code in self.wired()

    def __repr__(self):
        return "Bench(wired=%d)" % len(self.wired())


def describe(code):
    """Report what an instrument says it can do, as plain data."""
    profile = open_link(code).profile
    return {
        "code": profile.code,
        "channels": profile.channels,
        "dwell_ms": profile.dwell_ms,
        "reagents": list(profile.reagents),
    }
