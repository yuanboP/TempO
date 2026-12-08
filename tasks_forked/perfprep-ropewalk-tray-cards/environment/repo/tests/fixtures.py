from ropewalk.plan import LayPlan
from ropewalk.spindle import Spindle
from ropewalk.strand import Strand


def sample_plan():
    heart = Strand("heart-yarn", "Z", 3, heart=True)
    shroud = Strand("shroud", "S", 5, tarred=True)
    serving = Strand("serving", "S", 2)
    return LayPlan(
        [
            Spindle("H-1", heart, 4, hook="closed"),
            Spindle("H-1b", heart, 4),
            Spindle("S-3", shroud, 7),
            Spindle("S-4", shroud, 7, hook="closed"),
            Spindle("V-9", serving, 2),
        ]
    )
