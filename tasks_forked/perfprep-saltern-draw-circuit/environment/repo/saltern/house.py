"""The saltern floor: one bound cascade, then every pond on that plan."""

from saltern import cascade


class Saltern:
    def __init__(self, spec):
        self.spec = spec
        self.plan = cascade.bind_cascade(spec)

    def run_day(self, ponds):
        tickets = []
        for pond in ponds:
            tickets.append(self.plan.apply(pond))
        return tickets

    def preview_day(self, ponds):
        previews = []
        for pond in ponds:
            previews.append(self.plan.preview(pond))
        return previews

    def hold_back(self, ponds):
        held = []
        for pond in ponds:
            if not self.plan.within_band(pond):
                held.append(pond)
        return held

    def rake_passes(self):
        return self.plan.rake_passes
