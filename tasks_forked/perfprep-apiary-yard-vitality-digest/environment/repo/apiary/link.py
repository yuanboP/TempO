"""The gauge link: frames go out, frames come back.

A ``LinkSession`` speaks to the yard controller over a transport.  A frame
carries a list of gauge requests and comes back carrying the matching list
of readings, in order.
"""

from dataclasses import dataclass

from .model import Reading


class UnknownHive(LookupError):
    """The controller has no gauge bound to that hive."""


@dataclass(frozen=True)
class GaugeRequest:
    hive_id: str


def encode_frame(requests):
    return "|".join("G:" + r.hive_id for r in requests)


def decode_frame(payload):
    if not payload:
        return []
    out = []
    for cell in payload.split("|"):
        hive_id, temp, hum, mass = cell.split(",")
        out.append(Reading(hive_id, float(temp), float(hum), float(mass)))
    return out


class DictTransport:
    """Transport backed by an in-process table of gauge values."""

    def __init__(self, table):
        self.table = dict(table)

    def exchange(self, payload):
        if not payload:
            return ""
        cells = []
        for token in payload.split("|"):
            hive_id = token[2:]
            if hive_id not in self.table:
                raise UnknownHive(hive_id)
            temp, hum, mass = self.table[hive_id]
            cells.append("%s,%r,%r,%r" % (hive_id, temp, hum, mass))
        return "|".join(cells)


class LinkSession:
    """A live conversation with the yard controller."""

    def __init__(self, transport):
        self.transport = transport
        self.closed = False

    def submit(self, requests):
        """Exchange a frame of gauge requests for their readings."""
        if self.closed:
            raise RuntimeError("link session is closed")
        requests = list(requests)
        if not requests:
            return []
        return decode_frame(self.transport.exchange(encode_frame(requests)))

    def close(self):
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False
