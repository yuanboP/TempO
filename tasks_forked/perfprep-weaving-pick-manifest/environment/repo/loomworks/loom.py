"""Driving a loom through a draft."""

from .compile import build_plan


class LoomRun:
    """A run of one draft, advanced a pick at a time."""

    def __init__(self, draft):
        self.draft = draft
        self.plan = build_plan(draft)
        self.pick = 0
        self.shots = []

    @property
    def finished(self):
        return self.pick >= self.draft.pick_count

    def advance(self):
        """Weave the next pick and return what the loom did."""
        if self.finished:
            raise StopIteration("run complete")
        pick = self.pick
        shot = {
            "pick": pick,
            "shafts": self.plan.lift_at(pick),
            "weft": self.draft.weft_color(pick),
        }
        self.shots.append(shot)
        self.pick += 1
        return shot

    def weave(self):
        """Weave the whole draft and return every shot."""
        while not self.finished:
            self.advance()
        return list(self.shots)


def treadle_order(draft):
    """The treadles pressed, in weaving order, paired with their lifts."""
    plan = build_plan(draft)
    return [(treadle, plan.lift_at(pick))
            for pick, treadle in enumerate(draft.treadling)]
