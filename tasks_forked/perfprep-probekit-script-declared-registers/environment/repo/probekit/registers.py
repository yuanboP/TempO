
"""Registers and the sets a script declares."""


class UnknownRegister(KeyError):
    """Raised for a register name a set does not declare."""


class Register:
    """One declared register."""

    def __init__(self, name, offset, width=32, writable=True):
        self.name = name
        self.offset = offset
        self.width = width
        self.writable = writable

    def __repr__(self):
        return f"Register({self.name!r}, {self.offset:#x})"


class RegisterSet:
    """The registers one script declares, in declaration order."""

    def __init__(self, declared):
        self.declared = list(declared)
        self._by_name = {}
        for register in self.declared:
            self._by_name.setdefault(register.name, register)

    def named(self, name):
        """The register declared under a name."""
        try:
            return self._by_name[name]
        except KeyError:
            raise UnknownRegister(name) from None

    def declares(self, name):
        return name in self._by_name

    def names(self):
        return [r.name for r in self.declared]

    def order(self):
        """The declared registers, in the order the script wrote them."""
        for register in self.declared:
            yield register

    def __len__(self):
        return len(self.declared)
