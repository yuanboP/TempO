"""The pigment book the dye house buys against."""


class Pigment(object):
    __slots__ = ("name", "base", "absorb", "family")

    def __init__(self, name, base, absorb, family):
        self.name = name
        self.base = base
        self.absorb = absorb
        self.family = family

    def __repr__(self):
        return "Pigment(%r)" % self.name


_BOOK = {
    "madder": Pigment("madder", 0.412, 1.90, "root"),
    "weld": Pigment("weld", 0.377, 1.35, "leaf"),
    "woad": Pigment("woad", 0.508, 2.24, "leaf"),
    "cochineal": Pigment("cochineal", 0.641, 1.72, "insect"),
    "logwood": Pigment("logwood", 0.559, 2.61, "bark"),
    "quercitron": Pigment("quercitron", 0.334, 1.18, "bark"),
    "indigo": Pigment("indigo", 0.702, 2.95, "leaf"),
    "gallnut": Pigment("gallnut", 0.288, 0.96, "gall"),
}

PIGMENT_NAMES = tuple(sorted(_BOOK))


class UnknownPigment(KeyError):
    pass


def pigment(name):
    try:
        return _BOOK[name]
    except KeyError:
        raise UnknownPigment(name)


def family_of(name):
    return pigment(name).family
