"""Meter and account lookups over the book of record."""

from . import book


class UnknownMeter(KeyError):
    pass


class UnknownAccount(KeyError):
    pass


class Meter(object):
    __slots__ = ("id", "address", "district", "ceiling", "retired")

    def __init__(self, id, address, district, ceiling, retired=False):
        self.id = id
        self.address = address
        self.district = district
        self.ceiling = ceiling
        self.retired = retired

    def __repr__(self):
        return "Meter(%r, %r)" % (self.id, self.address)


_METERS = {}
for _rec in book.METERS:
    _METERS[_rec["id"]] = Meter(**_rec)


def meter(meter_id):
    try:
        return _METERS[meter_id]
    except KeyError:
        raise UnknownMeter(meter_id)


def all_meter_ids():
    return sorted(_METERS)


def meters_in(district):
    return [_METERS[mid] for mid in sorted(_METERS) if _METERS[mid].district == district]


def districts():
    return sorted({m.district for m in _METERS.values()})


def account_meters(account_id):
    try:
        return list(book.ACCOUNTS[account_id])
    except KeyError:
        raise UnknownAccount(account_id)


def account_ids():
    return sorted(book.ACCOUNTS)
