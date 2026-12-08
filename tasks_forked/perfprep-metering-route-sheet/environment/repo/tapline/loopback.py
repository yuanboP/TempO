"""A stand-in field bus, used by the test suite and by bench rigs."""

from . import book, transport


def synthetic_values(meter_ids=None):
    """Plausible index readings, stable for a given meter id."""
    if meter_ids is None:
        meter_ids = [rec["id"] for rec in book.METERS]
    out = {}
    for mid in meter_ids:
        n = int(mid.split("-")[1])
        out[mid] = 900 + (n * 149) % 1100
    return out


class LoopbackBus(object):
    def __init__(self, values, silent=()):
        self.values = dict(values)
        self.silent = set(silent)
        self.exchanges = 0

    def exchange(self, payload):
        self.exchanges += 1
        replies = []
        for kind, target, _arg in payload:
            if kind != "IDX":
                raise transport.BusError("unsupported frame %r" % (kind,))
            if target in self.silent or target not in self.values:
                replies.append((target, False, None))
            else:
                replies.append((target, True, self.values[target]))
        return replies


def loopback_link(values=None, silent=()):
    if values is None:
        values = synthetic_values()
    return transport.Concentrator(LoopbackBus(values, silent), tag="loopback")
