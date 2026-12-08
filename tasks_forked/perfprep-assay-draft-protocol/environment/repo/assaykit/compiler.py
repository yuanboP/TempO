"""Turn protocol source into a Plan.

Four passes run over every source: scan, lower each line to a Step, lay the
steps on the clock, then check the whole sequence for the things the bench
cannot physically do.
"""

from . import reagents
from . import tokens
from .plans import Plan, Step

VERBS = ("temper", "dose", "incubate", "read", "rinse")

MAX_DURATION = 7200.0
MAX_STEPS = 400


class ProtocolError(ValueError):
    """Raised when a protocol is well formed but not runnable."""


def _lower(line, table):
    if line.verb == "temper":
        if len(line.args) != 2:
            raise ProtocolError("line %d: temper takes <celsius> <hold>" % line.lineno)
        celsius = tokens.quantity(line.args[0], "C", line.lineno)
        hold = tokens.quantity(line.args[1], "s", line.lineno)
        if not -40.0 <= celsius <= 120.0:
            raise ProtocolError("line %d: %.1fC is outside the block range" % (line.lineno, celsius))
        return Step(kind="temper", seconds=hold, celsius=celsius)

    if line.verb == "dose":
        if len(line.args) != 2:
            raise ProtocolError("line %d: dose takes <reagent> <volume>" % line.lineno)
        entry = reagents.resolve(table, line.args[0])
        volume = tokens.quantity(line.args[1], "uL", line.lineno)
        if volume <= 0.0:
            raise ProtocolError("line %d: dose volume must be positive" % line.lineno)
        return Step(
            kind="dose",
            seconds=round(1.5 + volume / 50.0, 3),
            reagent=entry["name"],
            volume=volume,
            potency=entry["potency"],
        )

    if line.verb == "incubate":
        if len(line.args) != 1:
            raise ProtocolError("line %d: incubate takes <hold>" % line.lineno)
        hold = tokens.quantity(line.args[0], "s", line.lineno)
        if hold <= 0.0:
            raise ProtocolError("line %d: incubate hold must be positive" % line.lineno)
        return Step(kind="incubate", seconds=hold)

    if line.verb == "rinse":
        if len(line.args) != 1:
            raise ProtocolError("line %d: rinse takes <cycles>" % line.lineno)
        cycles = tokens.whole(line.args[0], line.lineno)
        if cycles < 1:
            raise ProtocolError("line %d: rinse needs at least one cycle" % line.lineno)
        return Step(kind="rinse", seconds=float(4 * cycles), cycles=cycles)

    if line.verb == "read":
        if len(line.args) != 2:
            raise ProtocolError("line %d: read takes <channel> <wavelength>" % line.lineno)
        wavelength = tokens.quantity(line.args[1], "nm", line.lineno)
        if not 200.0 <= wavelength <= 1000.0:
            raise ProtocolError("line %d: %.0fnm is off the detector" % (line.lineno, wavelength))
        return Step(kind="read", seconds=2.0, channel=line.args[0], wavelength=wavelength)

    raise ProtocolError("line %d: unknown verb %r" % (line.lineno, line.verb))


def _audit(steps):
    if len(steps) > MAX_STEPS:
        raise ProtocolError("protocol has %d steps, the deck holds %d" % (len(steps), MAX_STEPS))
    if not any(step.kind == "read" for step in steps):
        raise ProtocolError("protocol never reads anything")
    dosed = False
    dirty = False
    for step in steps:
        if step.kind == "dose":
            dosed = True
            if reagents.CABINET.get(step.reagent, (0, 0, False))[2]:
                dirty = True
        elif step.kind == "rinse":
            dirty = False
        elif step.kind == "read":
            if not dosed:
                raise ProtocolError("a read at %.1fs happens before any dose" % step.offset)
            if dirty:
                raise ProtocolError("a read at %.1fs follows an unrinsed reagent" % step.offset)


def compile_protocol(source, table=None):
    """Compile protocol *source* into a Plan."""
    table = reagents.default_table() if table is None else table
    lines = tokens.tokenize(source)

    head = lines[0]
    if head.verb != "protocol" or len(head.args) != 1:
        raise ProtocolError("a protocol must open with 'protocol <name>'")
    name = head.args[0]

    steps = []
    clock = 0.0
    for line in lines[1:]:
        step = _lower(line, table).at(clock)
        clock += step.seconds
        steps.append(step)

    if clock > MAX_DURATION:
        raise ProtocolError("protocol runs for %.0fs, the block is booked for %.0fs" % (clock, MAX_DURATION))

    _audit(steps)

    return Plan(
        name=name,
        steps=tuple(steps),
        duration=round(clock, 3),
        channels=tuple(sorted({s.channel for s in steps if s.kind == "read"})),
        doses=tuple(sorted({s.reagent for s in steps if s.kind == "dose"})),
    )
