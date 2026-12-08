class BrandBook:
    """Remaining sods grouped by iron brand, in the order they were recorded."""

    def __init__(self):
        self._buckets = {}
        self._recorded = []

    def record(self, brand, sod):
        bucket = self._buckets.get(brand)
        if bucket is None:
            bucket = []
            self._buckets[brand] = bucket
        bucket.append(sod)
        self._recorded.append(sod)

    def claim(self, brand):
        bucket = self._buckets.get(brand)
        if not bucket:
            return None
        return bucket.pop(0)

    def leftovers(self):
        still = set()
        for bucket in self._buckets.values():
            for sod in bucket:
                still.add(id(sod))
        return [sod for sod in self._recorded if id(sod) in still]
