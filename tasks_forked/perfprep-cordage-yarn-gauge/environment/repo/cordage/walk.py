from cordage import jennies
from cordage.catalog import ALLEYS
from cordage.exceptions import UnknownAlley


class Walk:
    def __init__(self, berths=None):
        if berths is None:
            berths = ALLEYS
        self._berths = {berth.name: berth for berth in berths}
        self._jennies = {}

    def berth_named(self, alley_id):
        try:
            return self._berths[alley_id]
        except KeyError:
            raise UnknownAlley(alley_id)

    def jenny_for(self, berth):
        held = self._jennies.get(berth.name)
        if held is None:
            held = jennies.align_jenny(berth.name, hook_span_cm=berth.hook_span_cm)
            self._jennies[berth.name] = held
        return held

    def alleys(self):
        return list(self._berths)


def sample_walk():
    return Walk(ALLEYS)
