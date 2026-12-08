"""The crucible: charged to tap temperature, then poured off."""


class Crucible:
    """A charged crucible sitting at tap temperature.

    A crucible is bound to one alloy spec for as long as it is up to heat.
    """

    def __init__(self, spec, ramp, tap_c):
        self.spec = spec
        self.ramp = ramp
        self.tap_c = tap_c
        self.pours = 0
        self.drawn_kg = 0.0

    @classmethod
    def charge(cls, spec):
        """Charge a crucible with ``spec`` and bring it up to tap."""
        ramp = []
        ceiling = spec.liquidus_c + 60.0
        target = spec.liquidus_c + 40.0
        temp = 20.0
        step = 0
        while temp < target:
            step += 1
            temp += (ceiling - temp) * 0.004
            if step % 25 == 0:
                ramp.append(round(temp, 3))
        for _ in range(spec.skim_passes):
            ramp.append(round(ramp[-1] - 0.5, 3))
        return cls(spec, tuple(ramp), int(ramp[-1]))

    def pour(self, cavities):
        """Draw enough metal for ``cavities`` cavities and return net weight."""
        gross = self.spec.charge_kg / 40.0 * cavities
        net = round(gross * (1.0 - self.spec.shrink_pct / 100.0), 4)
        self.pours += 1
        self.drawn_kg = round(self.drawn_kg + gross, 4)
        return net

    def heel_kg(self):
        return round(self.spec.charge_kg - self.drawn_kg, 4)

    def __repr__(self):
        return "<Crucible %s tap=%dC pours=%d>" % (
            self.spec.grade,
            self.tap_c,
            self.pours,
        )
