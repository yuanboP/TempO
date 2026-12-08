"""Turning a published Plan into something you can price a reading with."""


class RateTable:
    """A compiled plan: band names and cumulative cost per kWh step."""

    def __init__(self, plan, band_at, prefix):
        self.plan_id = plan.plan_id
        self.label = plan.label
        self._plan = plan
        self._band_at = band_at
        self._prefix = prefix

    def band_for(self, kwh):
        """Name of the band this consumption falls in."""
        if kwh < 0:
            raise ValueError("kwh must not be negative")
        if kwh >= len(self._band_at):
            return self._band_at[-1]
        return self._band_at[kwh]

    def charge(self, kwh):
        """Charge in whole cents, standing charge included."""
        if kwh < 0:
            raise ValueError("kwh must not be negative")
        if kwh <= self._plan.ceiling:
            milli = self._prefix[kwh]
        else:
            tail = self._plan.bands[-1].rate
            milli = self._prefix[-1] + (kwh - self._plan.ceiling) * tail
        return self._plan.standing_charge + (milli + 500) // 1000

    def steps(self):
        return len(self._prefix)


def compile_plan(plan):
    """Walk a plan's bands step by step and return its RateTable."""
    bands = plan.bands
    band_at = []
    prefix = []
    running = 0
    index = 0
    for kwh in range(0, plan.ceiling + 1):
        while index < len(bands) - 1 and kwh > bands[index].upto:
            index += 1
        band = bands[index]
        if kwh > 0:
            running += band.rate
        band_at.append(band.name)
        prefix.append(running)
    return RateTable(plan, band_at, prefix)
