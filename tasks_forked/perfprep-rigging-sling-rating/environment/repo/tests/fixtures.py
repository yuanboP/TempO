from riggingplan import Bar, Pick


def sample_rig():
    """A two-level rig: a short bar of twins beside a single heavy pick."""
    twins = Bar("B1", 40.0, [Pick("P1", 300.0), Pick("P2", 300.0)])
    return Bar("B0", 60.0, [twins, Pick("P3", 1200.0)])


def wide_rig(fanout=3, levels=3, pick_kg=120.0, tare_kg=40.0):
    """A fully populated rig, bars all the way down to the last level."""

    def build(prefix, level):
        if level == levels:
            return Pick("P" + prefix, pick_kg)
        legs = [build(prefix + str(i), level + 1) for i in range(fanout)]
        return Bar("B" + prefix, tare_kg, legs)

    return build("0", 0)
