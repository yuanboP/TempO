from sail_loft.errors import PlanMissing


class PlanChest:
    def __init__(self, plans=None):
        self._plans = dict(plans or {})

    def fetch(self, name):
        try:
            return self._plans[name]
        except KeyError as exc:
            raise PlanMissing(name) from exc

    def put(self, name, source):
        self._plans[name] = source

    def has(self, name):
        return name in self._plans

    def names(self):
        return tuple(self._plans.keys())
