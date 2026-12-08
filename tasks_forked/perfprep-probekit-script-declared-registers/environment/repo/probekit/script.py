
"""Working with a declared script."""

from .registers import UnknownRegister


def find(registers, name):
    """The first register declared under a name, in declaration order."""
    for register in registers.order():
        if register.name == name:
            return register
    raise UnknownRegister(name)


def offset_of(registers, name):
    """Where a named register sits."""
    return find(registers, name).offset


def writable(registers, name):
    """Whether a named register may be written."""
    return find(registers, name).writable
