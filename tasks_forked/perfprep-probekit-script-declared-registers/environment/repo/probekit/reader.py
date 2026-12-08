
"""Reading registers off a target."""

from .registers import UnknownRegister


class Target:
    """A device whose memory the probe reads."""

    def __init__(self, memory=None):
        self.memory = dict(memory or {})
        self.reads = 0

    def word(self, offset):
        self.reads += 1
        return self.memory.get(offset, 0)


def read(registers, target, name):
    """The value of one named register."""
    return target.word(registers.named(name).offset)


def read_window(registers, target, names):
    """A window of registers, resolved through the set's name map."""
    return {name: target.word(registers.named(name).offset)
            for name in names if registers.declares(name)}
