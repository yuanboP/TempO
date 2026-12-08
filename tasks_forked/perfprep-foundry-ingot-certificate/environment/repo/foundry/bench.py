"""Access to the optical emission bench in the assay room."""


class BenchIdle(RuntimeError):
    """Raised when the bench is started with nothing in the carousel."""


class AssayBench:
    """Reads coupon compositions off the optical emission bench.

    The carousel is loaded with coupons and the bench is started; the
    readings come back keyed by the sample identifier stamped on each
    coupon. Sample identifiers the assay room has never logged are simply
    absent from the readings.
    """

    def __init__(self, coupons):
        self._coupons = {
            sample_id: dict(composition)
            for sample_id, composition in dict(coupons).items()
        }

    def run_batch(self, sample_ids):
        loaded = list(sample_ids)
        if not loaded:
            raise BenchIdle("the bench cannot be started with an empty carousel")
        readings = {}
        for sample_id in loaded:
            coupon = self._coupons.get(sample_id)
            if coupon is not None:
                readings[sample_id] = dict(coupon)
        return readings

    def logged(self, sample_id):
        return sample_id in self._coupons

    def sample_ids(self):
        return sorted(self._coupons)
