"Assign parcels to lanes according to a plan."

from .parcels import Parcel

__all__ = ["Router"]


class Router:
    "Walks a plan for each parcel and keeps the running lane tallies."

    def __init__(self, plan):
        self.plan = plan
        self.counts = {lane.id: 0 for lane in plan.lanes}
        self.rejected = 0

    def _place(self, lane_id):
        "Book one parcel onto ``lane_id`` if that lane can still take it."
        lane = self.plan.lane(lane_id)
        if lane is None or not lane.in_service:
            return False
        if self.counts[lane.id] >= lane.capacity:
            return False
        self.counts[lane.id] += 1
        return True

    def dispatch(self, parcel):
        "Return the lane id the parcel goes to, or None if it cannot be placed."
        code = parcel.code if isinstance(parcel, Parcel) else parcel
        for lane in self.plan.lanes:
            if lane.accepts(code) and self.counts[lane.id] < lane.capacity:
                self.counts[lane.id] += 1
                return lane.id
        self.rejected += 1
        return None

    def run(self, parcels):
        "Dispatch every parcel and return the list of lane ids."
        return [self.dispatch(parcel) for parcel in parcels]

    def tally(self):
        "A copy of the per lane counts."
        return dict(self.counts)
