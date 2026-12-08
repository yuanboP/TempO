"""Walk a compiled Plan over a sample and record what the detector sees."""

from .plans import Reading, Result


class SampleError(ValueError):
    """Raised when a sample cannot be run against a plan."""


def execute(plan, sample):
    if not isinstance(sample, dict):
        raise SampleError("a sample is a mapping of channel -> concentration")

    loaded = 0.0
    warmth = 20.0
    readings = []

    for step in plan.steps:
        if step.kind == "temper":
            warmth = step.celsius
        elif step.kind == "dose":
            loaded += step.volume * step.potency
        elif step.kind == "rinse":
            loaded = round(loaded * (0.6 ** step.cycles), 6)
        elif step.kind == "read":
            level = float(sample.get(step.channel, 0.0))
            value = level * loaded / 100.0 + warmth / 1000.0 + step.wavelength / 10000.0
            readings.append(Reading(step.channel, step.offset, round(value, 6)))

    return Result(protocol=plan.name, readings=tuple(readings), duration=plan.duration)
