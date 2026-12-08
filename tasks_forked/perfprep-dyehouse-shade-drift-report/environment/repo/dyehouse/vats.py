"""Mixing vats and the house vat pool."""

import math

DEFAULT_CAPACITY = 48

CONDITIONING_STEPS = 900


class MixingVat(object):
    """A conditioned vat: a bath of slots plus its conditioning curve."""

    __slots__ = ("capacity", "curve", "bath")

    def __init__(self, capacity, curve):
        self.capacity = capacity
        self.curve = curve
        self.bath = [0.0] * capacity

    def reset(self):
        bath = self.bath
        for i in range(len(bath)):
            bath[i] = 0.0

    def reading(self):
        return sum(self.bath) / float(self.capacity)

    def slots_used(self):
        return sum(1 for v in self.bath if v)

    def __repr__(self):
        return "MixingVat(capacity=%d)" % self.capacity


def charge_vat(capacity=DEFAULT_CAPACITY):
    """Bring a vat up to working temperature and record its curve."""
    curve = []
    for slot in range(capacity):
        acc = 0.0
        base = (slot + 1) * 1e-4
        for step in range(CONDITIONING_STEPS):
            acc += math.sin(base * (step + 1))
        curve.append(acc / CONDITIONING_STEPS)
    return MixingVat(capacity, curve)


class _Loan(object):
    __slots__ = ("pool", "vat")

    def __init__(self, pool, vat):
        self.pool = pool
        self.vat = vat

    def __enter__(self):
        return self.vat

    def __exit__(self, exc_type, exc, tb):
        self.pool.give_back(self.vat)
        return False


class VatPool(object):
    """Keeps charged vats on the rail between jobs."""

    def __init__(self):
        self._idle = []

    def borrow(self, capacity=DEFAULT_CAPACITY):
        for i, vat in enumerate(self._idle):
            if vat.capacity == capacity:
                del self._idle[i]
                vat.reset()
                return _Loan(self, vat)
        return _Loan(self, charge_vat(capacity))

    def give_back(self, vat):
        vat.reset()
        self._idle.append(vat)

    def idle_count(self):
        return len(self._idle)

    def drain(self):
        self._idle = []


POOL = VatPool()
